
import pytest

from app.processing.retry_handler import execute_with_retry, calculate_retry_delay


def test_success_on_first_attempt():
    attempts = 0

    def operation():
        nonlocal attempts
        attempts += 1
        return "success"

    result = execute_with_retry(operation)

    assert result == "success"
    assert attempts == 1


def test_success_after_retries():
    attempts = 0

    def operation():
        nonlocal attempts
        attempts += 1

        if attempts < 3:
            raise ConnectionError("Temporary failure")

        return "success"

    result = execute_with_retry(operation)

    assert result == "success"
    assert attempts == 3


def test_failure_after_max_retries():
    attempts = 0

    def operation():
        nonlocal attempts
        attempts += 1
        raise ConnectionError("Database unavailable")

    with pytest.raises(ConnectionError):
        execute_with_retry(operation)

    assert attempts == 3

@pytest.mark.parametrize(
    "attempt, expected_delay",
    [
        (1, 2),
        (2, 4),
        (3, 8),
    ],
)
def test_calculate_retry_delay(attempt, expected_delay):
    assert calculate_retry_delay(attempt) == expected_delay


def test_calculate_retry_delay_rejects_zero():
    with pytest.raises(ValueError):
        calculate_retry_delay(0)