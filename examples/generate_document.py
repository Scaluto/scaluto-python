"""Render a multi-page template as a PDF document job (always asynchronous).

Run with: SCALUTO_API_KEY=scl_live_... python examples/generate_document.py
"""

from scaluto import Scaluto

client = Scaluto()

document = client.documents.create_and_poll(
    "tpl_8f2a9c3e0000000000000000",  # the template's tpl_... id
    ["pdf"],  # output modes: "images", "pdf", or both
    variables={"global": {"headline": "Q4 report"}},
    poll_interval=1.0,
    poll_timeout=120.0,
)

print(document.status)  # "succeeded", "partial" or "failed"
if document.outputs is not None:
    print(document.outputs.pdf_url)

if document.status == "partial":
    # Only the pages still in a failed state are re-queued.
    retried = client.documents.retry(document.id)
    print(retried.status)
