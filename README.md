# Trenova Python SDK

Install the local package with `python -m pip install .` using Python 3.11 or later.

```python
import os
from trenova import Trenova, TrenovaError

api = Trenova(base_url="https://dispatch.example.com", api_key=os.environ["TRENOVA_API_KEY"])
try:
    for page in api.customers.list_pages(limit=25):
        for customer in page["results"]:
            print(customer["name"])
    shipment = api.shipments.create({"reference": "PO-12345"}, idempotency_key="import-12345")
    print(shipment["id"])
except TrenovaError as error:
    print(error.status, error.problem)
```

Query keywords use snake_case. Request and response dictionaries use JSON field names. Set `timeout` in seconds and `retries` on the client. Use `None` to send explicit null.

## Authentication

Create an API key under **Admin → API keys** in Trenova. Store the token in a secret manager.
Use the gateway origin without a path. The client sends a bearer token over HTTPS.
Keep the key on a trusted server and grant only the permissions your integration needs.

## Development

Run `python3 tests/smoke.py` with Python 3.12 and the standard library.
The tests use a local HTTP fixture with a dummy credential. Generated operations and models
come from Trenova's OpenAPI contracts. Update those contracts before regenerating the client.

Use Conventional Commits. Release Please proposes the next version and changelog in a pull
request. Merging that PR creates a GitHub release with a downloadable package.
