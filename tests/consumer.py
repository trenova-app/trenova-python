import sys
from typing import get_args
from trenova import CustomerStatus, ShipmentDraft, Trenova, TrenovaError

assert "Active" in get_args(CustomerStatus)
assert "reference" in ShipmentDraft.__optional_keys__

api = Trenova(base_url=sys.argv[1], api_key="fixture")
assert [p["offset"] for p in api.customers.list_pages(limit=1, count=False)] == [0, 1]
assert api.search.search_records(resource=["shipment", "customer"])["order"] == "recent"
for status, send in [(404, lambda: api.customers.get("a/b")),
                     (422, lambda: api.shipments.create({"customerId": None, "reference": "demo"}))]:
    try:
        send()
    except TrenovaError as exc:
        assert exc.status == status
    else:
        raise AssertionError("Expected an API error")
