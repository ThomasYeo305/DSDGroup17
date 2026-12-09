# Model Consistency and Task 2 Integration Readiness

**Bristol Regional Food Network — Sprint 3**

## 1. End-to-end traceability

The i* models establish stakeholder intentions, strategic BPMN assigns organisational responsibilities, operational BPMN specifies process behaviour and Camunda implements it. Consistency requires preserving stakeholder goals across these transformations, not merely matching activity names (DSD Group 17, 2026a; 2026b).

| Stakeholder requirement | Strategic and operational refinement | Implementation evidence |
|---|---|---|
| Reliable product publication | Manage Product Listing and Validation → Validate Product Information → Publish Product | `validate_product()` and `publish_product()`; publication is simulated. |
| Trustworthy organic claims | Conditional certification verification and correction | `certificateValid` and `PENDING_VERIFICATION`; TC01–TC05 specify expected behaviour, but execution remains unconfirmed. |
| Accurate inventory | Manage Inventory and Seasonal Availability → stock validation and catalogue updates | `validate_inventory_information()` and `check_product_availability()`. |
| Reliable customer availability | Availability decision following stock and seasonal checks | Operate instances `6755399498731069` and `6755399498737037` demonstrate `AVAILABLE` and `UNAVAILABLE`, respectively. |

Evidence supports conceptual alignment and partial runtime consistency, but not persistent catalogue updates or order blocking (DSD Group 17, 2026c; 2026d).

## 2. Critical consistency evaluation

Certification should be conditional in the SR model, with certification details represented as a resource. Verification introduces publication delays but protects consumer trust; inventory validation increases producer effort but reduces inaccurate availability.

The repository audit identified matching worker registrations for only 1/6 listing marketplace job types and 8/10 inventory job types. Listing tests reference a newer process ID, while `retrieve-seasonal-products` and `check-seasonal-availability` lack matching registrations. Consequently, correctly modelled stakeholder requirements may remain unrealised during execution. Duplicate forms, inconsistent validation and product-name correlation further threaten interface consistency. Confirmation flags alone do not establish message delivery.

## 3. Verification and evidence limitations

Isolated Python checks passed **20/23 (87%)** without connecting to Camunda:

- Listing validation: 7/7.
- Inventory validation: 6/6.
- Availability rules: 7/7, including replenishment and seasonal boundaries.
- Additional requirements: 0/3; numeric names, omitted category/origin/dates and prices above the form's £2 maximum were accepted.

These failures expose a mismatch between user-facing constraints and service-level enforcement. Shared server-side validation would preserve business rules when Task 2 introduces alternative interfaces. Unit-level success cannot compensate for missing orchestration evidence.

## 4. Task 2 integration readiness

Separate worker modules and reusable inventory functions provide a foundation for maintainability. Extracting listing rules similarly would reduce duplicated logic across future APIs and workflows. A persistent catalogue with stable `productId`, consistent data types and distinct publication/availability states would establish a shared data contract. Operation-specific correlation, idempotency and concurrency protection would prevent duplicate or conflicting updates.

### Prioritised integration acceptance criteria

| Priority | Required change | Acceptance evidence |
|---|---|---|
| P1 | Reconcile process IDs, job types, forms and messages. | Both processes complete; correction, timeout and seasonal paths execute. |
| P1 | Introduce persistent shared product data. | Publish, deplete, block ordering and replenish using one identifier. |
| P2 | Align validation and protect concurrent updates. | All 23 checks pass; duplicate requests and simultaneous updates preserve consistent stock. |
| P2 | Document canonical interfaces and reusable rules. | Regression tests pass after component changes. |

## 5. Conclusion

The models provide a credible but conditional Task 2 foundation. Deployment reconciliation and persistent-data verification are release gates because unresolved interfaces undermine stakeholder-to-implementation traceability. The proposed acceptance criteria derive from Sprint 3 requirements; the Task 2 brief was unavailable.

## References

DSD Group 17 (2026a) *i-star Strategic Dependency and Strategic Rationale models*. [Unpublished project models]. Repository: `I Dependency and Rationale Model/`.

DSD Group 17 (2026b) *Strategic BPMN Model*. [Unpublished BPMN model]. Repository: `bpmn/Strategic BPMN Model.bpmn`.

DSD Group 17 (2026c) *Product Listing and Validation*. [Unpublished BPMN models, Python workers and test definitions]. Repository: `bpmn/Product listing and validation/`.

DSD Group 17 (2026d) *Inventory and Seasonal Availability Management*. [Unpublished BPMN models, Python workers and execution evidence]. Repository: `bpmn/Inventory and seasonal availability management/`, `Inventory_Service_Integration_Success.png` and `Inventory_Service_Integration_Unavailable.png`.
