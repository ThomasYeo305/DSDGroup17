# Legal, Ethical, Social and Professional (LESP) Considerations

## 1. Legal considerations

The Food Safety Act 1990 makes accurate product information important to consumer protection. Our listing forms capture allergen information and relevant dates, but validation gateways cannot establish whether producer declarations are truthful. Producers remain responsible for accuracy; retained listing records would support Quality and Traceability (P6). Use-by dates concern safety, whereas best-before dates concern quality (Food Standards Agency, n.d.a; n.d.b). These require distinct validation rules rather than interchangeable expiry checks.

Conditional organic certification checks support organic labelling requirements (Department for Environment, Food and Rural Affairs, n.d.) and reduce misleading claims under the Digital Markets, Competition and Consumers Act 2024. Simulated verification demonstrates workflow behaviour, not genuine certification compliance.

Under UK GDPR and the Data Protection Act 2018, producer contact and certification data should be limited to necessary fields. Role-based access, retention limits and restricted service payloads are priorities before deployment (Information Commissioner's Office, n.d.).

## 2. Ethical considerations

The producer's publication goal conflicts with customers' need for trustworthy information. Automatically approving organic claims during outages risks deception; permanent rejection unfairly penalises producers. The `PENDING_VERIFICATION` state provides a proportionate alternative, although notification delivery and controlled retries require runtime verification.

Inventory availability decisions protect customers against unavailable products but may restrict producer income. Replenishment should restore availability only within valid seasonal and food safety limits. Concurrent stock updates remain a risk: availability checks alone cannot guarantee that Order Processing (P3) prevents overselling.

## 3. Social considerations

BRFN's forty SMEs have varying technical experience. Structured Camunda Forms standardise submissions but may exclude producers with accessibility needs. Keyboard navigation, labelled fields and understandable correction messages should be tested with representative users. WCAG 2.2 AA provides a measurable target (World Wide Web Consortium, 2023), supporting the aims of the Equality Act 2010 without establishing compliance.

Accurate availability benefits families, community groups and independent restaurants. Promoting surplus stock supports Sustainability and Community Engagement (P7), provided food safety takes precedence over waste reduction.

## 4. Professional considerations

The BCS Code of Conduct prioritises competence, integrity and public interest (BCS, n.d.). Traceability from i* stakeholder goals through strategic and operational BPMN to Camunda validation and exception paths supports accountability. However, mismatched worker registrations and inconsistent validation weaken confidence in executable safeguards. Regression testing should prioritise certification timeouts, invalid submissions, zero stock and seasonal boundaries; Git history and documented results should distinguish verified behaviour from intended controls.

We used generative AI to refine and debug code we had already written, not to write the original implementation. We remain responsible for understanding, reviewing and testing suggested changes, consistent with the module's AI guidance.

## 5. Overall evaluation

Consumer safety and trustworthy publication take priority over automation speed. Before Task 2 integration, resolving worker mismatches, verifying persistent stock controls and testing accessibility should take precedence over additional features. Successful execution alone cannot establish legal compliance or ethical reliability.

## References


- BCS (n.d.) *BCS Code of Conduct for members* [online]. Available from: https://www.bcs.org/membership-and-registrations/become-a-member/bcs-code-of-conduct/ [Accessed 1 December 2026].
- Department for Environment, Food and Rural Affairs (n.d.) *Organic food: labelling and advertising rules* [online]. Available from: https://www.gov.uk/guidance/organic-food-labelling-rules [Accessed 1 December 2026].
- Food Standards Agency (n.d.a) *Allergen information for non-prepacked foods: best practice* [online]. Available from: https://www.food.gov.uk/business-guidance/allergen-information-for-non-prepacked-foods-best-practice-voluntary-information [Accessed 1 December 2026].
- Food Standards Agency (n.d.b) *Preparatory Stage E: Describe the product* [online]. Available from: https://myhaccp.food.gov.uk/article/1412/Preparatory-Stage-E-Describe-the-product [Accessed 1 December 2026].
- Information Commissioner's Office (n.d.) *A guide to the data protection principles* [online]. Available from: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/ [Accessed 1 December 2026].
- *Food Safety Act 1990* [online]. Available from: https://www.legislation.gov.uk/ukpga/1990/16/contents
- *Equality Act 2010* [online]. Available from: https://www.legislation.gov.uk/ukpga/2010/15/contents
- *Data Protection Act 2018* [online]. Available from: https://www.legislation.gov.uk/ukpga/2018/12/contents
- *Digital Markets, Competition and Consumers Act 2024* [online]. Available from: https://www.legislation.gov.uk/ukpga/2024/13/contents
- World Wide Web Consortium (2023) *Web Content Accessibility Guidelines (WCAG) 2.2* [online]. Available from: https://www.w3.org/TR/WCAG22/ [Accessed 1 December 2026].
