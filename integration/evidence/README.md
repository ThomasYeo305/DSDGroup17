# Sprint 3 execution evidence

Organise screenshots into `product-listing/`, `inventory-management/` and `cross-functionality/`. Use descriptive filenames identifying the scenario and outcome. Each evidence set should show the input or relevant process variables, execution path and persisted outcome where applicable.

## Confirmed seasonal test

- Date: 9 December 2026
- Marketplace version: 44
- Process instance: `2251799872869654`
- Test listing: `BRFN-6755399498749289` (Fresh Potatoes)
- Input: stock 80; availability 2026-11-01 through 2026-11-30.
- Result: timer-driven execution completed; SQLite showed `productAvailable=false`, `availabilityStatus=UNAVAILABLE`, `productStatus=UNAVAILABLE` and publication status `PUBLISHED`.

The test used deliberately expired seasonal dates. The daily timer was subsequently restored according to the team's confirmation.

The repository screenshots show earlier product listing, certificate correction, timeout, inventory correction, confirmation and seasonal execution evidence. Verify the actual screenshot contents and add final regression evidence for the revised Product Details form and new cross-functionality test. Do not label an untested scenario as passed. Redact secrets and personal data before committing evidence.
