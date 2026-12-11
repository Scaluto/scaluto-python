"""Retrieve a render by id, and manually poll it until it's done.

Run with: SCALUTO_API_KEY=scl_live_... python examples/retrieve_render.py rnd_...
"""

import sys
import time

from scaluto import Scaluto

client = Scaluto()


def main(render_id: str) -> None:
    render = client.renders.retrieve(render_id)
    print(render.id, render.status, render.url)

    # Equivalent to calling client.renders.poll(render_id), spelled out by hand:
    while render.status == "processing":
        time.sleep(1.0)
        render = client.renders.retrieve(render_id)
    print("final status:", render.status)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "rnd_example")
