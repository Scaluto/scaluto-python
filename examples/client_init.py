"""Client initialization: explicit key, environment variable, and config options.

Run with: SCALUTO_API_KEY=scl_test_... python examples/client_init.py
"""

import os

from scaluto import Scaluto

# Explicit API key:
client = Scaluto(api_key="scl_test_123")

# Or read SCALUTO_API_KEY from the environment (the common case for a server):
client = Scaluto()

# With config options:
client = Scaluto(
    api_key=os.environ.get("SCALUTO_API_KEY"),
    base_url="https://api.scaluto.com/v1",  # point this at API_BASE_URL if you self-host
    timeout=60.0,  # seconds
    max_retries=2,  # only GETs, or writes sent with an idempotency_key, are retried
    default_headers={"X-My-App": "1.0"},
)

# Also usable as a context manager:
with Scaluto() as ctx_client:
    me = ctx_client.account.me()
    print(f"Connected to workspace {me.workspace.get('name') if me.workspace else '?'}")
