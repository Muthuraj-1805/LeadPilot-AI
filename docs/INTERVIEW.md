# Technical walkthrough preparation
**30-minute structure:** 3 min problem and architecture, 8 min four live demo paths, 5 min scoring/guardrails, 6 min evaluation/failures, 4 min trade-offs, 4 min questions.

1. **Why agentic?** It is a bounded multi-step workflow that observes untrusted input, extracts structured facts, decides via policy and executes a controlled action, asks for missing info, and hands over. It is not an autonomous general agent. No need for LangGraph when states are small and explicit.
2. **Why FastAPI/Pydantic/SQLite?** FastAPI gives validated API and docs, Pydantic rejects malformed output, SQLite supports durable transactions/unique keys without infrastructure. In production move to PostgreSQL and separate workers.
3. **Walk a hot lead:** normalize → unique event lookup → stable identity → safety gate → model/rules → score 35+25+25+15=100 → transactional outbox → simulated invitation → preferred time → simulated request or calendar event.
4. **Warm/cold:** warm need alone (35) asks budget and timeline. Subsequent response merges known explicit fields. Cold clear nonbusiness is parked. Missing reachability or low confidence escalates, not silently discarded.
5. **Prompt injection:** model extracts, policy owns actions, prefilter quarantines obvious manipulation, Pydantic constrains shape (not factual correctness), templates constrain content. Regex isn't a complete defense; test more advanced attacks.
6. **Idempotency vs dedup:** unique source+event ID prevents identical webhook reprocessing; normalized email/phone/handle dedups identity across channels. Same message across channels suppresses redundant outreach; conflict review avoids unsafe merge.
7. **Reliability:** atomic lead/event/outbox write; retry and repair model JSON; delivery attempts recorded; failures marked in queue and handed over. Receiver must respect idempotency key. Retry original event for CRM failure.
8. **Evaluation:** accuracy = correct labels/32, confusion rows expected and columns predicted, precision = TP/(TP+FP), recall = TP/(TP+FN). Hot recall matters because a lost urgent project is expensive. Field metric exact-match over six fields incl null, so sparse records may inflate it. Local latency is measured wall-clock per event; cost offline $0 API, not total operating cost. Live prompt comparison is pending credentials.
9. **Why v2?** Its offline vocabulary recovered noisy hot leads that v1 missed. Do not equate offline rules with LLM results. Show case IDs and mismatches in report. Run live comparison before submission and interpret results rather than claiming the offline 100% generalizes.
10. **What is incomplete?** Real social/delivery/calendar integrations and live LLM credentials are not verified; scheduler, auth, identity verification, independent validation and true availability checks are production work.
11. **AI disclosure:** explain what ChatGPT generated, then demonstrate you have read code, edited/tested it and can defend decisions. Do not claim you wrote all code manually.

### Suggested interview flow

1. Minutes 0–3. Describe the problem and show the architecture diagram.
2. Minutes 3–11. Replay Hot booking, Warm clarification and opt-out, Cold parking, and adversarial review inside the CRM.
3. Minutes 11–16. Follow one event through the identity index, state transition, transaction and delivery key. Explain how a receiver deduplicates retries after a partial failure.
4. Minutes 16–22. Compare the two live prompts using Hot recall, score accuracy, routing and populated field extraction. Open a failure case, explain how exact matching treats wording differences, and distinguish provider latency from the offline baseline.
5. Minutes 22–26. Explain bounded model permissions, the local trust boundary, optional connectors and the production costs of a SQLite write lock around a model call.
6. Minutes 26–30. Take questions. Be ready to sketch a worker-based design and an independently labelled holdout.
