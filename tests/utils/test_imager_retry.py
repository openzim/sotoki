import threading
from http import HTTPStatus

import requests

from sotoki.utils.database.files import File
from sotoki.utils.imager import HostData, Imager


class _FakeFileQueue:
    def __init__(self, items: list[File], on_empty_pop=None):
        self._items = list(items)
        self._lock = threading.Lock()
        self._on_empty_pop = on_empty_pop

    def push(self, file: File):
        with self._lock:
            self._items.append(file)

    def pop(self) -> File | None:
        with self._lock:
            if not self._items:
                if self._on_empty_pop is not None:
                    self._on_empty_pop()
                return None
            return self._items.pop(0)

    def len(self) -> int:
        with self._lock:
            return len(self._items)


def test_imager_waits_for_in_flight_retry_before_completing(monkeypatch):
    """A host is not complete while its last image is in-flight and may be retried."""
    first_attempt_started = threading.Event()
    second_worker_popped = threading.Event()
    queue = _FakeFileQueue(
        [
            File(
                url="https://example.com/a.png",
                zim_path="images/a",
                download_attempts=0,
            )
        ],
        on_empty_pop=second_worker_popped.set,
    )
    imager = Imager()
    imager.nb_requested = 1
    imager.hosts["example.com"] = HostData(
        files_to_download=queue,  # type: ignore[arg-type]
        request_interval_milliseconds=0,
    )

    calls = 0
    calls_lock = threading.Lock()

    def worker_two():
        assert first_attempt_started.wait(timeout=2)
        imager.worker_loop()

    t2 = threading.Thread(target=worker_two)

    def fake_download_image(_file):
        nonlocal calls
        with calls_lock:
            calls += 1
            attempt = calls
        if attempt == 1:
            first_attempt_started.set()
            assert second_worker_popped.wait(timeout=2)
            # Let worker_two finish its empty-pop pass before raising 503.
            t2.join(timeout=0.05)
            resp = requests.Response()
            resp.status_code = HTTPStatus.SERVICE_UNAVAILABLE
            raise requests.HTTPError("503", response=resp)

    monkeypatch.setattr(imager, "download_image", fake_download_image)

    t1 = threading.Thread(target=imager.worker_loop)
    t1.start()
    t2.start()
    t1.join(timeout=5)
    t2.join(timeout=5)

    assert not t1.is_alive()
    assert not t2.is_alive()
    assert calls == 2
    assert imager.hosts["example.com"].download_success == 1
    assert imager.hosts["example.com"].in_flight == 0
    assert queue.len() == 0
    assert imager.all_hosts_done


def test_imager_completes_after_permanent_failure_with_in_flight(monkeypatch):
    """A host completes once an in-flight download fails permanently (404)."""
    queue = _FakeFileQueue(
        [
            File(
                url="https://example.com/missing.png",
                zim_path="images/missing",
                download_attempts=0,
            )
        ]
    )
    imager = Imager()
    imager.nb_requested = 1
    imager.hosts["example.com"] = HostData(
        files_to_download=queue,  # type: ignore[arg-type]
        request_interval_milliseconds=0,
    )

    def fake_download_image(_file):
        resp = requests.Response()
        resp.status_code = HTTPStatus.NOT_FOUND
        raise requests.HTTPError("404", response=resp)

    monkeypatch.setattr(imager, "download_image", fake_download_image)

    imager.worker_loop()

    assert imager.hosts["example.com"].download_failure == 1
    assert imager.hosts["example.com"].in_flight == 0
    assert imager.nb_failed == 1
    assert imager.all_hosts_done
