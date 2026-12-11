"""Create a scheduled workflow, trigger it manually, and poll the run.

Run with: SCALUTO_API_KEY=scl_live_... python examples/workflows.py
"""

from scaluto import Scaluto

client = Scaluto()

workflow = client.workflows.create(
    name="Daily social card",
    template_id="tpl_8f2a9c3e0000000000000000",
    trigger="schedule",
    schedule={"cron": "0 9 * * *"},
    timezone="UTC",
    destination_webhook_url="https://example.com/hooks/scaluto-workflow",
)
print(workflow.id, workflow.enabled)

# Trigger a run right now, outside the schedule, and wait for it to finish:
run = client.workflows.runs.trigger_and_poll(workflow.id, data={"headline": "Hello"})
print(run.status, run.render_id)

client.workflows.pause(workflow.id)
client.workflows.resume(workflow.id)

for recent_run in client.workflows.runs.list(workflow.id, limit=5):
    print(recent_run.id, recent_run.status)
