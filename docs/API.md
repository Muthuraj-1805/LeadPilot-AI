# API and simulator payloads

Use the local FastAPI Swagger UI at `http://127.0.0.1:8000/docs`. The demo is intended for synthetic data on localhost.

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Extractor, prompt, provider, delivery and Calendar modes |
| `POST /api/webhook/website` | Website submission |
| `POST /api/webhook/instagram` | Instagram simulator message |
| `GET /api/leads` | Lead records with audit and outbox. Use `?summary=true` for table rows |
| `GET /api/leads/{lead_id}` | One lead with qualification, activity and outbox |
| `POST /api/leads/{lead_id}/book` | Submit a future timezone-aware `slot` for an eligible Hot lead |
| `POST /api/leads/{lead_id}/review` | Record a named `owner` and optionally set `close` to true |
| `GET /api/errors` | Failed extraction, delivery and booking activity |
| `GET /api/evaluation` | Available offline and live reports keyed by mode |
| `POST /api/maintenance/expire` | Send unanswered 48-hour clarifications to Sales review |

**Website**

```json
{"submission_id":"web-001","name":"Asha Demo","email":"asha@example.test","message":"I am the founder. Need a website, budget INR 100000, urgent this week."}
```

**Instagram simulator**

```json
{"event_id":"ig-001","sender":{"username":"asha_demo","email":"asha@example.test"},"message":{"text":"Budget 100000, urgent this week."}}
```

The source scopes event IDs. Reusing a source and ID returns the existing lead and sets `duplicate_event`. Reusing a normalized email, phone or handle resolves a known identity. Conflicting matches create a review record without overwriting either match. Email and phone captured in the payload take precedence over explicit `Email:` or `Phone:` fields in the message. Identity values come from the simulator and require verification before production use.

A booking body looks like `{"slot":"2027-01-12T11:30:00+05:30"}`. Simulated requests return `mode=simulated` and `state=requested`. A review body looks like `{"owner":"Sales reviewer","close":false}`. Malformed webhooks return `422`, unavailable processing returns `503`, unknown source or lead lookups return `404`, and disallowed booking or review transitions return `409`.
