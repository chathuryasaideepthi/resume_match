import os
import time
import random
import threading
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=API_KEY)

MODEL_NAME = "gemini-3.5-flash-lite"


# BULK REQUEST RATE LIMITING

# Default: wait at least 2 seconds between bulk request starts.
# Configure through .env if needed.
BULK_REQUEST_INTERVAL = float(
    os.getenv("GEMINI_BULK_REQUEST_INTERVAL_SECONDS", "2")
)

if BULK_REQUEST_INTERVAL < 0:
    raise ValueError("Gemini bulk request interval cannot be negative")

_bulk_request_lock = threading.Lock()
_last_bulk_request_time = 0.0


def wait_for_bulk_request_slot():
    """
    Ensure bulk Gemini requests are spaced apart.
    Thread-safe for multiple workers in this process.
    """

    global _last_bulk_request_time

    with _bulk_request_lock:

        elapsed = time.monotonic() - _last_bulk_request_time

        remaining = BULK_REQUEST_INTERVAL - elapsed

        if remaining > 0:
            time.sleep(remaining)

        _last_bulk_request_time = time.monotonic()


# NORMAL GEMINI REQUEST

def generate_response(prompt: str):
    """
    Normal Gemini request.
    Existing single-resume functionality remains unchanged.
    """

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text


# BULK GEMINI REQUEST WITH RETRIES

def generate_bulk_response(prompt: str, max_attempts: int = 5):
    """
    Gemini request specifically for bulk resume processing.

    Features:
    1. Configurable delay between request attempts.
    2. Exponential backoff for temporary failures.
    3. Random jitter to avoid repeated synchronized retries.
    """

    retryable_status_codes = {
        408, 429, 500, 502, 503, 504
    }

    for attempt in range(max_attempts):

        try:
            # Wait before every API attempt.
            wait_for_bulk_request_slot()

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response")

            return response.text

        except Exception as error:

            status_code = (
                getattr(error, "code", None)
                or getattr(error, "status_code", None)
            )

            response_obj = getattr(error, "response", None)

            if status_code is None and response_obj is not None:
                status_code = getattr(
                    response_obj, "status_code", None
                )

            message = str(error).lower()

            is_network_error = any(
                phrase in message
                for phrase in (
                    "timeout",
                    "connection reset",
                    "connection refused",
                    "temporarily unavailable"
                )
            )

            is_retryable = (
                status_code in retryable_status_codes
                or is_network_error
            )

            if not is_retryable or attempt == max_attempts - 1:
                raise

            delay = min(2 ** (attempt + 1), 60)
            delay += random.uniform(0, 1)

            print(
                f"Gemini temporary failure. "
                f"Retry {attempt + 1}/{max_attempts - 1} "
                f"after {delay:.1f} seconds."
            )

            time.sleep(delay)
