# Product Listing and Validation

## Process

The producer submits product details through Tasklist. The marketplace validates the information and requests manual correction if invalid. For organic claims, a separate certification verification process checks the sandbox registry and returns a result. Successful validation permits publication; invalid certification requires correction. A verification timeout persists a pending record and queues manual follow-up.

## Deployment identifiers

| Participant | Process ID |
|---|---|
| Producer | `Process_1rsj5f4` |
| Marketplace | `brfn-s3-marketplace-clean` |
| Certification service | `brfn-s3-ocvs-clean` |

The latest uploaded BPMN defines a `PT5M` certification timeout. Verify the deployed version before demonstrating it.

Forms: `Product Details.form` (initial submission and correction) and `Corrected Organic Certificate Form.form`. The product and certificate correction messages must remain distinct (`brfn-s3-corrected-product-details` and `brfn-s3-corrected-certificate-details`). Correlation uses the generated `listingId`.

Worker: `integration/product_listing_workers.py`. The Python validator expects seasonal dates `availabilityStartDate` and `availabilityEndDate`, optional `harvestDate` and required `bestBeforeDate`, along with product details, stock, unit and allergen declaration. Verify those keys in the actual deployed form.

Publication writes a `PUBLISHED` record and calculates availability from stock and dates. A timed-out listing uses `PENDING_VERIFICATION`, not publication. The certificate registry and notification outbox are prototype components.
