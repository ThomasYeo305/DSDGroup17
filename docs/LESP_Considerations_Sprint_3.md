# Legal, Ethical, Social and Professional (LESP) Considerations

As Sprint 3 approaches completion, our focus has shifted from process modelling and automation towards evaluating the wider implications of the developed system. This evaluation considers how our design decisions support stakeholder requirements and identifies remaining areas for improvement before final delivery.

## 1. Legal Considerations

The Food Safety Act 1990 and applicable food information requirements make accurate product listings essential. Our product submission and validation workflow provides a basis for capturing allergen information and relevant dates. However, automated validation cannot guarantee that producer declarations are truthful. Producers remain responsible for their accuracy, while listing and order records should support food safety investigations through Quality and Traceability (P6). Use-by dates concern safety, whereas best-before dates primarily indicate quality (Food Standards Agency, n.d.).

Organic certification verification supports compliance with organic labelling rules and helps prevent misleading claims under the Digital Markets, Competition and Consumers Act 2024.

The UK GDPR and Data Protection Act 2018 also influence our handling of producer information. Before deployment, access permissions, data retention and information shared with external services require review to ensure personal data is processed lawfully and proportionately (Information Commissioner's Office, n.d.).

## 2. Ethical Considerations

Our process design highlights a conflict between efficient product publication and consumer trust. Automatically approving organic claims during verification outages could mislead customers, whereas permanently rejecting them could unfairly disadvantage producers. Retaining a pending status with clear notifications and controlled retries offers a balanced approach for handling service failures.

The inventory workflow reflects the need to prevent customers from ordering unavailable products. Replenishment must not restore availability outside the seasonal period or override relevant food safety restrictions. These safeguards balance producer income against consumer protection.

## 3. Social Considerations

BRFN supports forty local SMEs with varying levels of technical experience. Our decision to use structured Camunda Forms supports a more consistent listing process, but usability and accessibility still require evaluation. Clear instructions, understandable validation messages and keyboard accessibility would reduce barriers to participation, supporting the Equality Act 2010 and WCAG 2.2 AA as an accessibility target.

Reliable stock information benefits families, community groups and independent restaurants. It also supports Sustainability and Community Engagement (P7) by helping producers promote surplus stock. Nevertheless, reducing food waste must not take priority over food safety.

## 4. Professional Considerations

The BCS Code of Conduct emphasises competence, integrity and public interest (BCS, n.d.). At this stage, our i* SD and SR models, strategic BPMN, operational BPMN and Camunda workflows provide the basis for assessing traceability between stakeholder goals and system behaviour. Validation gateways, certification service tasks and exception paths should be reviewed against these goals before final delivery.

Final testing should prioritise invalid submissions, verification outages, zero stock, replenishment and expired seasonal availability. Concurrent stock updates also require consideration to prevent overselling during integration with Order Processing (P3). Git history, peer review and documented test outcomes provide evidence of professional accountability. Any simulated verification service must be clearly distinguished from genuine certification checks.

## 5. Overall Evaluation

Our Sprint 3 evaluation identifies the central trade-off between efficient automation, accessibility and regulatory compliance. Although the project has progressed substantially, functional execution alone does not demonstrate legal compliance or ethical reliability. Final testing and review are therefore necessary to establish whether the implemented controls adequately protect customers, support producers and provide a maintainable foundation for Task 2 integration.

## References

- BCS (n.d.) *BCS Code of Conduct for members*. Available from: https://www.bcs.org/membership-and-registrations/become-a-member/bcs-code-of-conduct/ [Accessed 1 December 2026].
- Department for Environment, Food and Rural Affairs (n.d.) *Organic food: labelling and advertising rules*. Available from: https://www.gov.uk/guidance/organic-food-labelling-rules [Accessed 1 December 2026].
- Food Standards Agency (n.d.) *Allergen information for non-prepacked foods: best practice*. Available from: https://www.food.gov.uk/business-guidance/allergen-information-for-non-prepacked-foods-best-practice-voluntary-information [Accessed 1 December 2026].
- Food Standards Agency (n.d.) *Preparatory Stage E: Describe the product*. Available from: https://myhaccp.food.gov.uk/article/1412/Preparatory-Stage-E-Describe-the-product [Accessed 1 December 2026].
- Information Commissioner's Office (n.d.) *A guide to the data protection principles*. Available from: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/ [Accessed 1 December 2026].
- UK Parliament (1990) *Food Safety Act 1990*. Available from: https://www.legislation.gov.uk/ukpga/1990/16/contents
- UK Parliament (2010) *Equality Act 2010*. Available from: https://www.legislation.gov.uk/ukpga/2010/15/contents
- UK Parliament (2018) *Data Protection Act 2018*. Available from: https://www.legislation.gov.uk/ukpga/2018/12/contents
- UK Parliament (2024) *Digital Markets, Competition and Consumers Act 2024*. Available from: https://www.legislation.gov.uk/ukpga/2024/13/contents
- World Wide Web Consortium (2023) *Web Content Accessibility Guidelines (WCAG) 2.2*. Available from: https://www.w3.org/TR/WCAG22/ [Accessed 1 December 2026].
