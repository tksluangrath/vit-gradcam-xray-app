import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import settings  # noqa: E402
from utils.retry import with_retry  # noqa: E402


def test_with_retry_retries_then_raises(monkeypatch):
    monkeypatch.setattr(settings, "DOWNLOAD_RETRY_DELAY", 0)
    calls = []

    def flaky(x):
        calls.append(x)
        if len(calls) < settings.DOWNLOAD_RETRIES:
            raise OSError("down")
        return x * 2

    assert with_retry(flaky, 21) == 42
    assert len(calls) == settings.DOWNLOAD_RETRIES

    with pytest.raises(OSError):
        with_retry(lambda: (_ for _ in ()).throw(OSError("always")))
