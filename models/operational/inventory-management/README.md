# Inventory and Seasonal Availability Management

## Process

The producer selects a published product by its unique `listingId`. A worker retrieves the existing stock and seasonal dates and populates the update form. The marketplace validates the update and requests manual correction when necessary. A valid update calculates availability, persists the record and sends a confirmation to the producer process.

| Participant | Process ID |
|---|---|
| Producer | `g17-producer-update-inventory` |
| Marketplace | `Process_1fwdt0e` |

Forms include Select Product, Update stock quantity and availability period, correct inventory information and View and assess submitted inventory details (retain as a supporting form even if not bound to an active task).

Worker: `integration/inventory_workers.py`. Job types and message names use the `g17-` namespace. Inventory messages correlate on `inventoryUpdateId`; product identity uses `listingId`.

## Availability rule

A product is available if stock is greater than zero and the current Europe/London date falls within the inclusive start/end dates. Zero stock or an out-of-season date makes it unavailable without changing its publication status.

The separate timer path runs on `R/P1D` in the latest uploaded BPMN. It retrieves seasonal listings and updates their availability. A short one-shot cycle can be used in a controlled test; restore daily operation afterward. The gateway represents a batch summary; actual persistence recalculates each product individually. Mixed-product execution needs further regression testing.

Invalid listing IDs may cause a technical failure rather than a user-friendly recovery loop. Producer ownership is not enforced in the current prototype.
