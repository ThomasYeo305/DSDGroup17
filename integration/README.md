# Python integration

The final worker scripts connect to Camunda using `CamundaAsyncClient`, register job workers, complete service tasks and publish correlated messages. Each inspected final worker registers 12 job types.

| File | Purpose |
|---|---|
| `product_listing_workers.py` | Product validation, manual correction messaging, sandbox certificate checks, publication and timeout handling |
| `inventory_workers.py` | Product retrieval, inventory validation, correction, availability, persistence and confirmation |
| `sandbox_certificates.json` | Test certificate registry (JSON list of strings) |

The workers read `BRFN_DB` for the shared database path; otherwise each defaults to `brfn.sqlite3` beside its own script. The product worker also reads `BRFN_CERTIFICATES`, defaulting to `sandbox_certificates.json` relative to the current working directory. Both enable Camunda SDK environment-file loading.

Run both from this directory using the root README instructions. On a clean database, first publish a product. Check the printed database paths and registered job counts. Use a single authoritative copy of each worker to avoid competing job consumers.

See [database](database/README.md) and [evidence](evidence/README.md).
