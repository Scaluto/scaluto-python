"""List templates: manual pagination and automatic iteration.

Run with: SCALUTO_API_KEY=scl_live_... python examples/list_templates_pagination.py
"""

from scaluto import Scaluto

client = Scaluto()

# Automatic: iterates every page lazily, fetching more only as needed.
print("All templates:")
for template in client.templates.list(limit=50):
    print(" -", template.id, template.name)

# Manual pagination, if you want control over when the next request happens:
print("\nFirst page, by hand:")
page = client.templates.list(limit=10, q="launch")
for template in page.data:
    print(" -", template.id, template.name)

while page.has_more:
    next_page = page.get_next_page()
    if next_page is None:
        break
    page = next_page
    for template in page.data:
        print(" -", template.id, template.name)
