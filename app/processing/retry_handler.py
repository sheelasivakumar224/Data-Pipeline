
import logging
import time
from pymongo.errors import AutoReconnect, NetworkTimeout

MAX_RETRIES = 3
BASE_RETRY_DELAY = 2

logger = logging.getLogger(__name__)

def calculate_retry_delay(attempt: int) -> int:
    if attempt < 1:
        raise ValueError("Attempt must be greater than zero")

    return BASE_RETRY_DELAY * (2 ** (attempt - 1))


def execute_with_retry(operation, max_retries=MAX_RETRIES):
    for attempt in range(1, max_retries + 1):
        try:
            return operation()
        except (ConnectionError, TimeoutError, AutoReconnect, NetworkTimeout):
            logger.exception(
                "Operation failed on attempt %s of %s",
                attempt,
                max_retries
            )

            if attempt == max_retries:
                raise

            delay = calculate_retry_delay(attempt)
            time.sleep(delay)
