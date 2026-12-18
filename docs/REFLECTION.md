# Reflection

I kept the model at the extraction boundary. The most consequential decisions about scoring, consent, status, and outbound copy live in Python policy and can be audited and tested without a model. The SQLite transaction commits the lead, event and outbox together. A receiving service still needs to deduplicate the action key because a timeout can happen after it accepts a request.

Testing through the actual browser exposed a reply race in the automation script. I changed the check to wait for the reply form to finish loading before typing, then verified the complete flow in Edge. The demo uses synthetic payloads and captures local behavior, including consent revocation and a deliberately failed delivery.

The evaluation is a small development sample. Its exact-match fields reveal wording and normalization differences that a production CRM may treat as equivalent. I would add a held-out multilingual benchmark, calibrate confidence against human judgement, and track Hot recall, false positives, first response time, escalation acceptance and cost per completed consultation. Before using real customer data I would add signed intake, verified consent, authenticated operator access, durable workers and an availability check.
