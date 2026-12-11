"""Official Python SDK for the Scaluto API.

.. code-block:: python

    import os
    from scaluto import Scaluto

    client = Scaluto(api_key=os.environ["SCALUTO_API_KEY"])
    render = client.renders.create(template_id=12)
    print(render.url)

See the README for a full tour, and docs/api.md in the backend repo (or
https://scaluto.com/docs) for the API reference this SDK implements.
"""

from ._exceptions import (
    APIConnectionError,
    APIConnectionTimeoutError,
    AuthenticationError,
    ConflictError,
    ForbiddenError,
    InsufficientCreditsError,
    InternalServerError,
    InvalidRequestError,
    NotFoundError,
    PayloadTooLargeError,
    RateLimitError,
    ScalutoError,
)
from ._pagination import Page
from ._polling import DEFAULT_POLL_INTERVAL, DEFAULT_POLL_TIMEOUT
from ._version import __version__
from .client import Scaluto
from .resources import MAX_ASSET_UPLOAD_BYTES, RenderFile, UploadableFile
from .webhooks import (
    DEFAULT_TOLERANCE_SECONDS,
    WebhookSignatureError,
    verify_render_webhook_signature,
    verify_webhook_endpoint_signature,
)

__all__ = [
    "__version__",
    "Scaluto",
    # Errors
    "ScalutoError",
    "AuthenticationError",
    "ForbiddenError",
    "InvalidRequestError",
    "NotFoundError",
    "ConflictError",
    "InsufficientCreditsError",
    "PayloadTooLargeError",
    "RateLimitError",
    "InternalServerError",
    "APIConnectionError",
    "APIConnectionTimeoutError",
    # Pagination / polling
    "Page",
    "DEFAULT_POLL_INTERVAL",
    "DEFAULT_POLL_TIMEOUT",
    # Assets / files
    "MAX_ASSET_UPLOAD_BYTES",
    "UploadableFile",
    "RenderFile",
    # Webhooks
    "WebhookSignatureError",
    "DEFAULT_TOLERANCE_SECONDS",
    "verify_render_webhook_signature",
    "verify_webhook_endpoint_signature",
]
