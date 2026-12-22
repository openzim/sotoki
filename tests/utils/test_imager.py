from unittest.mock import patch

import pytest

from sotoki.utils.imager import Imager

BADGE = "https://upload.wikimedia.org/wikipedia/commons/thumb/4/43/CC_Zero_badge.svg/"


@pytest.mark.parametrize(
    ("requested", "expected"),
    [
        (88, 120),
        (120, 120),
        (121, 250),
        (4000, 3840),
    ],
)
def test_wikimedia_thumbnail_width(requested, expected):
    suffix = "px-CC_Zero_badge.svg.png?download=1"
    url = f"{BADGE}{requested}{suffix}"
    imager = Imager()

    with patch("sotoki.utils.imager.FileDatabase") as database:
        path = imager.defer(url)
        queued = database.return_value.push.call_args.args[0]

    assert queued.url == f"{BADGE}{expected}{suffix}"
    assert queued.zim_path == path == f"images/{imager.get_digest_for(url)}"


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/thumb/a/a9/Example.jpg/88px-Example.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/a/a9/88px-Example.jpg",
        f"{BADGE}page1-88px-CC_Zero_badge.svg.png",
    ],
)
def test_other_image_urls_are_preserved(url):
    with patch("sotoki.utils.imager.FileDatabase") as database:
        Imager().defer(url)
        assert database.return_value.push.call_args.args[0].url == url


def test_wikimedia_thumbnail_preserves_explicit_path():
    url = (
        "https://thumb.wikimedia.org/wikipedia/commons/thumb/"
        "a/a9/Example.jpg/88px-Example.jpg"
    )
    with patch("sotoki.utils.imager.FileDatabase") as database:
        Imager().defer(url, path="static/example.jpg")
        queued = database.return_value.push.call_args.args[0]

    assert queued.url == url.replace("88px-", "120px-")
    assert queued.zim_path == "static/example.jpg"
