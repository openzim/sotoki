import argparse
from unittest.mock import MagicMock

import pytest
from bs4 import BeautifulSoup
from defusedxml import sax

from sotoki.entrypoint import parse_question_tags
from sotoki.posts import PostFirstPasser, PostGenerator
from sotoki.tags import TagFinder
from sotoki.utils.database.posts import PostsDatabase
from sotoki.utils.database.tags import TagsDatabase
from sotoki.utils.html import Rewriter
from sotoki.utils.shared import context, shared


@pytest.mark.parametrize("value", ["", "python, ", ",c++"])
def test_invalid_question_tags(value):
    with pytest.raises(argparse.ArgumentTypeError):
        parse_question_tags(value)


@pytest.fixture
def archive(monkeypatch):
    for field in (
        "database",
        "executor",
        "progresser",
        "renderer",
        "creator",
        "rewriter",
        "usersdatabase",
    ):
        monkeypatch.setattr(shared, field, MagicMock(), raising=False)
    monkeypatch.setattr(shared, "online_domain", "stackoverflow.com", raising=False)
    monkeypatch.setattr(shared, "postsdatabase", PostsDatabase(), raising=False)
    monkeypatch.setattr(shared, "tagsdatabase", TagsDatabase(), raising=False)
    monkeypatch.setattr(
        context, "question_tags", parse_question_tags("python, c++,python")
    )
    return shared


@pytest.mark.parametrize(
    ("filtered", "answered_only", "expected"),
    [(True, False, [1, 3]), (True, True, [1]), (False, False, [1, 2, 3])],
)
def test_both_xml_passes(archive, monkeypatch, filtered, answered_only, expected):
    if not filtered:
        monkeypatch.setattr(context, "question_tags", frozenset())
    monkeypatch.setattr(context, "without_unanswered", answered_only)
    for key, tag in enumerate(["python", "java", "c++"], 1):
        TagFinder().processor({"TagName": tag, "Count": "1", "Id": str(key)})
    assert ("java" in archive.tagsdatabase.tags_ids.inverse) is not filtered

    rows = []
    for key, tags in enumerate(["|java|python|", "|java|", "&lt;c++&gt;"], 1):
        answers = (
            f'<answers><answer Id="{10+key}" Score="1"/></answers>' if key != 3 else ""
        )
        rows.append(
            f'<post Id="{key}" Score="1" Title="Example" Tags="{tags}" '
            f'Body="body" CreationDate="2024-01-01T00:00:00">{answers}</post>'
        )
    dump = "<posts>" + "".join(rows) + "</posts>"
    first = PostFirstPasser()
    for stage in (first, PostGenerator()):
        sax.parseString(dump.encode(), stage.walker(processor=stage.processor))

    indexed = [
        next(iter(call.kwargs["mapping"]))
        for call in archive.database.pipe.zadd.call_args_list
        if call.args[0] == archive.postsdatabase.questions_key()
    ]
    pages = [call.args[0] for call in archive.renderer.get_question.call_args_list]
    assert indexed == expected
    assert [post["Id"] for post in pages] == expected
    assert first.nb_answers == (1 if filtered else 2)
    if filtered:
        assert pages[0]["Tags"] == ["python"]
        archive.database.pipe.sadd.assert_called_once_with("answer_ids", "11")
    else:
        archive.database.pipe.sadd.assert_not_called()


@pytest.mark.parametrize("included", [True, False])
def test_answer_shortcut(archive, included, monkeypatch):
    archive.database.safe_command.return_value = included
    link = BeautifulSoup('<a href="/a/11">answer</a>', "html.parser").a
    assert link is not None
    Rewriter().rewrite_relative_link(link, "../")
    archive.database.safe_command.assert_called_once_with(
        "sismember", "answer_ids", "11"
    )
    if included:
        monkeypatch.setattr(context, "question_tags", frozenset())
        original = BeautifulSoup('<a href="/a/11">answer</a>', "html.parser").a
        assert original is not None
        Rewriter().rewrite_relative_link(original, "../")
        assert link["href"] == original["href"]
    else:
        assert not link.has_attr("href")
    assert link.text == "answer"


def test_empty_tags_removed_before_pagination(archive):
    tags = archive.tagsdatabase
    tags.tags_ids.update({1: "python", 2: "c++"})
    archive.database.get_set_count.side_effect = [3, 0]
    tags.update_filtered_counts()
    archive.database.pipe.zadd.assert_called_once_with(
        tags.tags_key(), mapping={"python": 3}
    )
    archive.database.pipe.zrem.assert_called_once_with(tags.tags_key(), "c++")
    assert dict(tags.tags_ids) == {1: "python"}
