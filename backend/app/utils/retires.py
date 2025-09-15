# Small retry helper with exponential backoff
import asyncio
import logging
from typing import Callable, Any

logger = logging.getLogger("kisansahayak.retries")

async def retry_async(fn: Callable[..., Any], *args, retries: int = 5, initial_delay: float = 1.0, max_delay: float = 30.0, **kwargs):
    delay = initial_delay
    for attempt in range(1, retries + 1):
        try:
            return await fn(*args, **kwargs)
        except Exception as e:
            logger.warning("Attempt %d failed: %s", attempt, str(e))
            if attempt == retries:
                logger.error("All retries failed.")
                raise
            await asyncio.sleep(delay)
            delay = min(delay * 2, max_delay)
