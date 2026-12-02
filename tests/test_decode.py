import sys
import threading

from mdurl import DECODE_DEFAULT_CHARS, decode
from mdurl._decode import decode_cache


def test_decode_multi_byte():
    assert decode("https://host.invalid/%F0%9F%91%A9") == "https://host.invalid/👩"


def test_decode_invalid_utf8():
    assert decode("https://host.invalid/%CF") == "https://host.invalid/\ufffd"
    assert decode("https://host.invalid/%C0%bf") == "https://host.invalid/\ufffd\ufffd"
    # This is different from `urllib.parse.unquote`. We add 3 * \ufffd as does
    # Javascript upstream, urllib only adds 2 * \ufffd.
    assert (
        decode("https://host.invalid/%F1%81%d1%45")
        == "https://host.invalid/\ufffd\ufffd\ufffdE"
    )


def test_decode_thread_safety():
    url = "https://example.com/a%20b/%2F%3F%25"
    exclude = DECODE_DEFAULT_CHARS + "%"
    expected = "https://example.com/a b/%2F%3F%25"
    errors: list[Exception] = []

    def worker(barrier: threading.Barrier) -> None:
        barrier.wait()
        try:
            assert decode(url, exclude) == expected
        except Exception as exc:
            errors.append(exc)

    orig_interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        for _ in range(30):
            decode_cache.clear()
            barrier = threading.Barrier(8)
            threads = [
                threading.Thread(target=worker, args=(barrier,)) for _ in range(8)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            assert not errors
    finally:
        sys.setswitchinterval(orig_interval)
