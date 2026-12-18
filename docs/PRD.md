# Mini PRD — LeadPilot AI
**Problem:** Small technology-services teams receive fragmented website and social enquiries. Manual interpretation, duplicate copying and inconsistent follow-ups cause missed opportunities.

**Users:** Sales coordinator, salesperson/consultant, operations manager and prospective customer. Sales needs fast routing and evidence, not unconstrained autonomous messaging.

**Scope:** Normalize simulated channel webhooks; extract qualification; resolve stable contact identities; score; invite hot leads to consult, ask warm leads for information, park cold leads; hand sensitive/uncertain leads to humans; surface audit, errors, results and feedback. Out of scope: production Meta integration, payment, autonomous pricing, real customer data, complex sales forecasting.

**User journey:** Customer sends an enquiry → CRM stores one record → agent extracts explicit fields → deterministic policy assigns a score and route → automated template or human escalation → customer replies with a preferred time or details → owner accepts handover or closes. Opt-out is respected globally across known aliases.

**Acceptance criteria:** Two sources; schema validated; duplicate event safe; no unsafe automated action; valid transitions; 30+ labelled evaluation cases; measurable routing, fields, class recall/precision, latency and cost; human reviewer can inspect reason and history.

**Pilot targets (not achieved or measured in production):** median speed-to-first-action under 60s; hot recall ≥90% on independent test set; opt-out violations zero; duplicate follow-up rate zero; human handover acceptance within one business day; monitor conversion-to-consultation, false hot rate, queue age, actual cost per lead and API failure rate. Compare metrics against a manually labelled baseline, monitor languages independently.

**Risks:** Prompt manipulation, stale identity, accidental outreach, missed urgent opportunities, hallucinations, unsafe PII, uncertain availability and API outages. Controls: schema, deterministic rule/action separation, scoped unique keys, idempotent outbox, capped outreach, approved templates, audit and human review. Production launch requires authentication, verified consent, privacy and retention policy, provider integration tests, load tests, human staffing, fresh held-out evaluation and business approval.
