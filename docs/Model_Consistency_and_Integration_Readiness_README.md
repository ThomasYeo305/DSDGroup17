# Model Consistency and Task 2 Integration Readiness

**Bristol Regional Food Network — Sprint 3**

## 1. End-to-end traceability

The strategic BPMN establishes business responsibilities, refined through i* stakeholder dependencies, operational BPMN and Camunda implementation.

### Product Listing and Validation

- **Publication:** The producer's publication goal maps to Manage Product Listing and Validation, then Validate Product Information and Publish Product. `validate_product()` checks submissions; `publish_product()` simulates publication.
- **Trust:** Organic certification dependencies map to conditional verification and correction routes. `certificateValid` controls verification outcomes; `PENDING_VERIFICATION` prevents premature publication following timeout. TC01–TC05 document coverage of non-organic publication, valid certification, certificate correction, product correction and timeout. Execution is not independently confirmed.

### Inventory and Seasonal Availability Management

- **Accuracy:** The producer's inventory goal maps to Manage Inventory and Seasonal Availability, then stock validation, catalogue updates and availability decisions. `validate_inventory_information()` checks stock and dates; `check_product_availability()` determines availability.
- **Customer availability:** Completed Camunda Operate instances `6755399498731069` and `6755399498737037` show `AVAILABLE` (in season and in stock) and `UNAVAILABLE` (out of stock), respectively. Persistence and actual order blocking remain unverified.

## 2. Critical consistency evaluation

Conceptual alignment exceeds deployment consistency. Certification should be conditional in the SR model, with certification details represented as a resource. Verification delays publication but improves trust; inventory validation increases producer effort but protects accuracy.

Repository inspection found matching worker registrations for only 1/6 listing marketplace job types and 8/10 inventory job types. Listing tests target a newer process ID; `retrieve-seasonal-products` and `check-seasonal-availability` lack matching registrations. Duplicate forms, inconsistent validation and product-name correlation risk deployment failures or conflicting updates. Confirmation flags alone cannot demonstrate message delivery.

## 3. Business-rule verification

Isolated Python function checks, using supplied inputs and expected outputs without connecting to Camunda, passed **20/23**:

- Listing validation: 7/7, covering valid submissions, invalid prices, fractional/Boolean stock and certificate presence.
- Inventory validation: 6/6, covering valid inputs, zero stock, invalid quantities and dates.
- Availability: 7/7, covering stock depletion, replenishment and inclusive seasonal boundaries.
- Additional target requirements: 0/3; numeric names, omitted category/origin/dates and prices exceeding the form's £2 maximum were accepted.

These findings establish rule-level behaviour, not end-to-end execution.

## 4. Task 2 integration readiness

Separate worker modules support maintainability. Reusable inventory functions separate business rules from orchestration; listing validation should follow this pattern for shared API use.

Both workflows need a persistent catalogue, stable `productId`, consistent data types and distinct publication/availability states. Operation-specific correlation, idempotent writes and concurrency protection would prevent duplicate or conflicting updates.

### Integration acceptance criteria

1. **Deployment:** Reconcile BPMN, job types, forms and messages; register missing seasonal workers.
2. **Reliability:** Demonstrate correction, certification timeout, scheduled availability and producer acknowledgement.
3. **Shared data:** Publish, deplete stock, block ordering and replenish using one persistent identifier; verify duplicate requests create no duplicate writes.
4. **Maintainability:** Align form and worker validation, repeat regression checks and document canonical interfaces.

## 5. Conclusion

Both functionalities provide a credible Task 2 foundation, but full readiness depends on interface reconciliation, persistence and runtime verification. The Task 2 brief was unavailable; acceptance criteria therefore reflect Sprint 3 requirements rather than confirmed Task 2 specifications.
