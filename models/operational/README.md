# Operational BPMNs

This directory contains the two executable collaborations and their Camunda Forms.

- [Product Listing and Validation](product-listing/README.md)
- [Inventory and Seasonal Availability Management](inventory-management/README.md)

Deploy the latest BPMNs and referenced forms to the same authorised Camunda cluster. Do not change process IDs, form IDs, job types or message names without coordinating the worker implementation. The workflows share the `listings` SQLite table through their Python workers, not a direct BPMN message between the two functionalities.
