# Bristol Regional Food Network — Group 17

UWE | UFCFTR-30-3 | Task 1 — Sprint 3

## Overview

This project models and automates two producer-facing functionalities of the Bristol Regional Food Network (BRFN) marketplace:

1. Product Listing and Validation — product submission, validation, manual correction, conditional organic certification verification and publication.
2. Inventory and Seasonal Availability Management — retrieval by listing ID, stock and seasonal updates, validation, correction, confirmation and scheduled availability checks.

Camunda orchestrates the executable BPMN processes and human tasks. Python workers implement business rules, publish correlated messages and persist records in a shared SQLite database. The organic certification service is a sandbox implementation, not a live external certification API.

## Repository navigation

| Directory | Contents |
|---|---|
| [docs](docs/) | Business and stakeholder analysis, backlog, sprint plan, roles, contribution matrix, LESP and model consistency documentation |
| [models/i-star](models/i-star/) | Actor dependencies and rationale |
| [models/strategic](models/strategic/) | Enterprise-level BPMN |
| [models/operational](models/operational/) | Executable BPMNs and Camunda Forms |
| [integration](integration/) | Python workers and sandbox certificate registry |
| [integration/database](integration/database/) | Shared persistence documentation |
| [integration/testing](integration/testing/) | Development test utilities and regression scenarios |
| [integration/evidence](integration/evidence/) | Operate, Tasklist and database test evidence |

## Prerequisites

- Python 3.10 or later, with a version supported by the Camunda Python SDK used by the group.
- Access to the group's authorised Camunda 8 cluster, Web Modeler, Tasklist and Operate.
- Valid cluster client credentials and the group's working `requirements.txt`.
- Both final worker files and `sandbox_certificates.json` in `integration/`.

## Setup (Windows PowerShell)

Open a terminal in the repository root. Create a virtual environment and install the project's dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Use the Camunda-generated environment configuration for the authorised cluster. Save it locally as `integration/.env`; never commit real credentials. Both workers enable SDK environment-file loading. The environment configuration must match the installed SDK and cluster. A placeholder `.env.example` may be included for reference.

Ensure `.gitignore` excludes `.env`, virtual environments, Python caches and local SQLite database files. Do not commit personal information or live credentials in test evidence.

The sandbox registry is a JSON array of test certificate strings, for example `["ORG-12345"]`. It is not evidence of real certification.

## Deploy models and forms

1. Open the latest operational BPMNs in Web Modeler and deploy them to the authorised cluster.
2. Deploy the associated Camunda Forms separately to the same cluster; preserve their form IDs and task bindings.
3. Verify the job types, message names and correlation expressions match the final worker files. The inventory timer should use `R/P1D` for normal daily operation.
4. Check that the Product Details form keys include `harvestDate`, `bestBeforeDate`, `availabilityStartDate` and `availabilityEndDate`. Correct any generated date keys before testing.

## Run the workers

Use two terminals, activate the same virtual environment in each and change into `integration/` before running:

Terminal 1:

```powershell
cd integration
$env:BRFN_DB = Join-Path (Get-Location) 'brfn.sqlite3'
$env:BRFN_CERTIFICATES = Join-Path (Get-Location) 'sandbox_certificates.json'
python product_listing_workers_final.py
```

Terminal 2 (from the repository root):

```powershell
cd integration
$env:BRFN_DB = Join-Path (Get-Location) 'brfn.sqlite3'
python inventory_workers_g17.py
```

Both workers should register 12 job types and use the same database path. Do not run obsolete worker versions at the same time. If the final files have been renamed in the repository, adjust the commands accordingly.

The database is created by the product worker on its first persisted listing or timeout. Publish a valid product before attempting inventory retrieval on a fresh database.

## Demonstration sequence

1. Start the producer Product Listing process in Tasklist and submit a complete valid product.
2. Follow the execution in Operate and record the generated `listingId` after publication.
3. Start G17 Producer Update Inventory and enter that listing ID. Verify the retrieved product details in the update form.
4. Change stock or seasonal dates, submit and confirm that the inventory update completes and is persisted.
5. Demonstrate a correction scenario and show previously captured organic verification and automatic seasonal timer evidence.

See [testing](integration/testing/README.md) for the regression scenarios and [database documentation](integration/database/README.md) for inspection commands.

## Scope and limitations

This is a coursework prototype, not a production marketplace. Publication persists a listing locally; it does not deliver a live customer storefront. Organic certification uses test data. Timeout notifications are queued for manual follow-up, not sent by email. Producer ownership checks and invalid-ID recovery need further work. The seasonal BPMN uses a batch-level gateway while the worker persists per-product availability; mixed-product regression testing is recommended. Customer checkout, payment and settlement remain outside the two implemented functionalities.

## Academic documentation

See `docs/` for the contribution matrix, LESP evaluation, model consistency and integration readiness, and AI usage disclosure. The team should verify that the final documents accurately describe its work and that repository access is available to assessors.
