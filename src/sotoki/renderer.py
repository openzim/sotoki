#!/usr/bin/env python

import datetime
from typing import Any

from jinja2 import Environment, PackageLoader
from jinja2_pluralize import pluralize_dj

from sotoki.utils.html import get_slug_for
from sotoki.utils.paginator import Paginator
from sotoki.utils.shared import context, shared


def number_format(number: int, *, short: bool = False):
    try:
        number = int(number)
    except Exception:
        return number

    if not short:
        return f"{number:,}"

    try:
        if number <= 10000:  # noqa: PLR2004
            return f"{number:,}"
        # pick the suffix from the rounded value so 999,950+ shows as 1M, not 1,000k
        fnumber, suffix = round(number / 1000, 1), "k"
        if fnumber >= 1000:  # noqa: PLR2004
            fnumber, suffix = round(number / 1000000, 1), "M"
        return f"{fnumber:,.1f}".removesuffix(".0") + suffix
    except Exception:
        return number


def number_format_short(number: int):
    return number_format(number, short=True)


def date_format(adate: datetime.datetime | str, fmt: str = "%b %d '%y at %H:%M"):
    if adate:
        try:
            if not isinstance(adate, datetime.datetime):
                adate = datetime.datetime.fromisoformat(adate)
        except ValueError:
            pass
        else:
            return adate.strftime(fmt)
    return adate


def extend_questions(questions):
    for post_id, score in questions:
        yield shared.postsdatabase.get_question_details(post_id=post_id, score=score)


def get_user_details(user_id):
    user = shared.usersdatabase.get_user_full(user_id)
    if not user:
        return {"deleted": True, "name": user_id}
    user["slug"] = get_slug_for(user["name"])
    user["deleted"] = False
    return user


class SortedSetPaginator(Paginator):
    def __init__(self, set_name: str, per_page: int = 10, at_most: int | None = None):
        self.set_name = set_name
        self.at_most = at_most
        super().__init__(per_page=per_page)

    def get_count(self):
        total = shared.database.get_set_count(self.set_name)
        if self.at_most:
            return min([self.at_most, total])
        return total

    def query(self, bottom: int, _: int):
        return shared.database.query_set(
            self.set_name, start=bottom, num=self.per_page, scored=True
        )


class ListPaginator(Paginator):
    def __init__(self, src: list, per_page: int = 10, at_most: int | None = None):
        self.src = src
        self.at_most = at_most
        super().__init__(per_page=per_page)

    def get_count(self):
        total = len(self.src)
        if self.at_most:
            return min([self.at_most, total])
        return total

    def query(self, bottom: int, top: int):
        return self.src[bottom:top]


class Renderer:
    def __init__(self):
        # disabling autoescape as we are mosty inputing HTML content from SE dumps
        # that we trust already (should not include any XSS)
        self.env = Environment(  # nosec
            loader=PackageLoader("sotoki"), autoescape=False  # noqa: S701
        )
        self.env.filters["int"] = int
        self.env.filters["user"] = get_user_details
        self.env.filters["number"] = number_format
        self.env.filters["number_short"] = number_format_short
        self.env.filters["datetime"] = date_format
        self.env.filters["datetime"] = date_format
        self.env.filters["pluralize"] = pluralize_dj
        self.env.filters["question_score"] = shared.postsdatabase.get_question_score
        self.env.filters["has_accepted"] = (
            shared.postsdatabase.question_has_accepted_answer
        )
        self.env.filters["rewrote"] = shared.rewriter.rewrite
        self.env.filters["rewrote_comment"] = shared.rewriter.rewrite_comment
        self.env.filters["rewrote_string"] = shared.rewriter.rewrite_string
        self.env.filters["slugify"] = get_slug_for
        self.global_context = {
            "shared": shared,
            "context": context,
        }

    def get_question(self, post: dict):
        """Single question HTML for ZIM"""
        return self.env.get_template("question.html").render(
            body_class="question-page",
            whereis="questions",
            post=post,
            to_root="../../",
            title=shared.rewriter.rewrite_string(post["Title"]),
            **self.global_context,
        )

    def get_all_questions_for_page(self, page):
        """All tags listing HTML for ZIM"""
        return self.env.get_template("questions.html").render(
            body_class="questions-page",
            whereis="questions",
            title="Highest Voted Questions",
            popular_tags=shared.database.query_set(
                shared.tagsdatabase.tags_key(), num=10, scored=False
            ),
            questions=extend_questions(page),
            to_root="./",
            page_obj=page,
            **self.global_context,
        )

    def get_all_tags_for_page(self, page):
        """All tags listing HTML for ZIM"""

        def extend_tags(tags):
            for tag in tags:
                yield (
                    tag[0],
                    tag[1],
                    shared.tagsdatabase.get_tag_detail(tag[0], "excerpt"),
                )

        return self.env.get_template("tags.html").render(
            body_class="tags-page",
            whereis="tags",
            tags=extend_tags(page),
            to_root="./",
            title="Tags",
            page_obj=page,
            **self.global_context,
        )

    def get_tag_for_page(self, tag, page):
        """Single Tag page HTML for ZIM"""
        return self.env.get_template("tag.html").render(
            body_class="tagged-questions-page",
            whereis="questions",
            to_root="../../",
            title=f"Highest Voted '{tag}' Questions",
            questions=extend_questions(page),
            page_obj=page,
            nb_questions=shared.tagsdatabase.get_numquestions_for_tag(tag),
            **self.global_context,
            **shared.tagsdatabase.get_tag_full(tag),
        )

    def get_user(self, user: dict[str, Any]):
        """User profile HTML for ZIM"""
        return self.env.get_template("user.html").render(
            body_class="user-page",
            whereis="users",
            to_root="../../",
            title=f"User {user['DisplayName']}",
            **self.global_context,
            **user,
        )

    def get_users_for_page(self, page):
        """All users listing HTML for ZIM"""

        def extend_users(users):
            for user_id in users:
                yield get_user_details(user_id=user_id)

        return self.env.get_template("users.html").render(
            body_class="users-page",
            whereis="users",
            users=extend_users(page),
            to_root="./",
            title="Users",
            page_obj=page,
            **self.global_context,
        )

    def get_about_page(self):
        total_questions = shared.database.get_set_count(
            shared.postsdatabase.questions_key()
        )
        stats = shared.postsdatabase.get_questions_stats()
        percent_answered = stats["nb_answered"] / total_questions
        return self.env.get_template("about.html").render(
            body_class="about-page",
            whereis="about",
            to_root="./",
            title="About",
            most_recent_date=datetime.datetime.fromtimestamp(
                stats["most_recent_ts"], datetime.UTC
            ).strftime("%B %-d %Y"),
            total_questions=total_questions,
            nb_answers=stats["nb_answers"],
            nb_answered=stats["nb_answered"],
            percent_answered=percent_answered * 100,
            total_users=shared.usersdatabase.nb_users,
            total_tags=shared.database.get_set_count(shared.tagsdatabase.tags_key()),
            **self.global_context,
        )
