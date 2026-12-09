# Shared SQLite database

Both workers access the same local SQLite file, normally `integration/brfn.sqlite3`. The product worker creates the `listings` table on its first persisted listing. The inventory worker expects an existing database and published record.

## Tables

| Table | Columns |
|---|---|
| `listings` | `listing_id` (TEXT primary key), `status` (TEXT), `product_json` (TEXT containing JSON) |
| `notification_outbox` | `listing_id` (TEXT primary key), `message` (TEXT), `status` (TEXT) |

The outbox is created when a certification timeout notification is queued. It does not deliver email.

Publication status (`PUBLISHED` or `PENDING_VERIFICATION`) is separate from availability (`AVAILABLE` or `UNAVAILABLE`). JSON fields include `stockQuantity`, `availabilityStartDate`, `availabilityEndDate`, `productAvailable`, `availabilityStatus` and `productStatus`.

## Inspect data

From the integration directory after a successful publication:

```powershell
python -c "import sqlite3,json; c=sqlite3.connect('brfn.sqlite3'); print(*[(r[0],r[1],json.loads(r[2])) for r in c.execute('SELECT listing_id,status,product_json FROM listings')],sep=chr(10))"
```

Back up the database using SQLite's backup API before controlled tests. Avoid editing the database to simulate successful business execution; if seeding a test case, document the setup and verify that the worker performs the actual state transition. Keep local databases out of Git and use fictional test data.
