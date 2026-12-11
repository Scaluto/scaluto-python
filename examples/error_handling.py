"""Catching every documented error code with the right exception class.

Run with: SCALUTO_API_KEY=scl_live_... python examples/error_handling.py
"""

from scaluto import (
    APIConnectionError,
    APIConnectionTimeoutError,
    ConflictError,
    ForbiddenError,
    InsufficientCreditsError,
    InvalidRequestError,
    NotFoundError,
    RateLimitError,
    Scaluto,
    ScalutoError,
)

client = Scaluto()

try:
    render = client.renders.create(template_id=999_999_999)
    print(render.status)
except NotFoundError as e:
    print(f"Template not found: {e.message} (request_id={e.request_id})")
except InvalidRequestError as e:
    print(f"Bad request on field {e.param!r}: {e.message}")
except ForbiddenError:
    print("This API key's scopes don't allow creating renders")
except InsufficientCreditsError:
    print("Workspace is out of credits -- nothing was charged")
except ConflictError:
    print("Duplicate external_id, or an Idempotency-Key reused with a different body")
except RateLimitError as e:
    print(f"Rate limited; retry after {e.retry_after}s")
except APIConnectionTimeoutError:
    print("The request timed out before getting a response")
except APIConnectionError:
    print("Network error -- never reached the API at all")
except ScalutoError as e:
    # Catches anything else this SDK raises, e.g. InternalServerError.
    print(f"Scaluto API error: {e.code} - {e.message}")
