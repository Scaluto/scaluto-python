"""Render a still image from a template, then an async gif with polling.

Run with: SCALUTO_API_KEY=scl_live_... python examples/render_image.py
"""

from scaluto import Scaluto

client = Scaluto()

# Synchronous by default for a still image: waits up to 30s and returns the
# finished render.
render = client.renders.create(
    template_id=12,  # the number shown in the editor's API tab, or the template's raw UUID
    modifications={
        "title": {"text": "Launch day", "color": "#ffffff", "font_size": 64},
        "logo": {"image_url": "https://example.com/logo.png"},
    },
    output={"format": "png"},
    external_id="order-8841",
)

print(render.status)  # "completed" (or "processing" if it ran past the 30s sync wait)
print(render.url)  # where the file is -- None until completed

# A gif defaults to async, and any render can be made async explicitly.
# create_and_poll() submits it and polls until it finishes, instead of you
# writing the polling loop yourself:
gif = client.renders.create_and_poll(
    template_id=12,
    output={"format": "gif"},
    poll_interval=1.0,
    poll_timeout=60.0,
)
print(gif.status, gif.url)
