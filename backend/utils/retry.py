import logging
import time
from typing import Any, Callable

from config import settings

logger = logging.getLogger(__name__)


def with_retry(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Call fn, retrying DOWNLOAD_RETRIES times with exponential backoff."""
    delay = settings.DOWNLOAD_RETRY_DELAY
    for attempt in range(1, settings.DOWNLOAD_RETRIES + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            if attempt >= settings.DOWNLOAD_RETRIES:
                logger.error("All %d attempts failed: %s", attempt, exc)
                raise
            logger.warning("Attempt %d failed: %s. Retrying in %.0fs", attempt, exc, delay)
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("DOWNLOAD_RETRIES must be at least 1")
