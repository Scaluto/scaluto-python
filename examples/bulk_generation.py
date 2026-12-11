"""Start a bulk render run from CSV text, and check on its progress.

Bulk jobs are a tracking object on /v1 today, not a one-call pipeline, and
downloading results isn't available via the API yet -- see
docs/api.md#not-in-the-api-yet in the backend repo.

Run with: SCALUTO_API_KEY=scl_live_... python examples/bulk_generation.py
"""

from scaluto import Scaluto

client = Scaluto()

csv_text = "name,title\nAcme,Launch day\nWidgetCo,New arrivals\n"

job = client.bulk_jobs.create(
    file_name="rows.csv",
    csv=csv_text,
    template_id="tpl_8f2a9c3e0000000000000000",
)
print(job.id, job.total_records, job.status)

# Poll for progress by hand -- bulk jobs have no built-in poll() helper,
# since "complete" here means the job owner has reported it done, not that
# the API finished rendering something on its own:
job = client.bulk_jobs.retrieve(job.id)
print(job.rendered_count, "/", job.total_records, "rendered so far")

# Once you've rendered (or given up on) every row yourself:
client.bulk_jobs.update(job.id, failed_count=0)
job = client.bulk_jobs.complete(job.id)
print(job.status)
