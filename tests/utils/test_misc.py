from urllib.parse import urlparse

import pytest

from sotoki.utils.misc import rebuild_uri


@pytest.mark.parametrize(
    ("port", "expected"),
    [
        (None, "https://example.org:8443/path"),
        (8080, "https://example.org:8080/path"),
        ("", "https://example.org/path"),
    ],
)
def test_rebuild_uri_port(port, expected):
    uri = urlparse("https://example.org:8443/path")
    assert rebuild_uri(uri, port=port).geturl() == expected
