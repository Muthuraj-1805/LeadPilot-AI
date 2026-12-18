# LeadPilot AI
A human-supervised lead qualification and routing system for a small technology-services business. Prewise AI Engineer take-home assessment.

## Run locally (Python 3.11+)
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn leadpilot.api:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. API docs at http://127.0.0.1:8000/docs. SQLite is created automatically. The UI offers synthetic sample cases, source selection, event replay, an interactive booking request, CRM history, human review, evaluation and failed-delivery queue.

### Live qualification (required for final LLM comparison)
The default offline extractor is intentionally deterministic and does **not** call an LLM. To enable the schema-validated LLM:
```powershell
$env:EXTRACTOR="live"
$env:OPENAI_API_KEY="YOUR_LOCAL_KEY"
$env:OPENAI_MODEL="gpt-4o-mini"
python -m uvicorn leadpilot.api:app --host 127.0.0.1 --port 8000
python -m evaluation.run --mode live
```
On Linux/macOS use `export VAR=value`. Environment variables are listed in .env.example (the file is a reference, not automatically loaded). Never commit credentials. Supply actual input/output USD per million token rates if cost reporting is required. This compares both versioned prompts using the same model on the same 32 cases. With no key, only offline measurements can be made; the mandatory live-model/prompt comparison is **pending**, not claimed complete.

### Tests and evaluation
```bash
python -m unittest discover -s tests -v
python -m evaluation.run
```
Results: [readable evaluation](evaluation/REPORT.md), [structured results](evaluation/results.json), [dataset](evaluation/dataset.json). Live evaluation writes LIVE_REPORT.md and live_results.json. Both use isolated temporary SQLite files, disabling real delivery and calendar.

## Workflow
See [architecture](docs/ARCHITECTURE.md), [scoring rubric](docs/SCORING.md), [prompt pack](prompts/README.md), [mini PRD](docs/PRD.md), [reflection](docs/REFLECTION.md), [interview guide](docs/INTERVIEW.md), and [demo script](docs/DEMO.md).
FastAPI provides HTTP transport, Pydantic validates the canonical schema and LLM responses, Python orchestrates the steps (no framework lock-in), SQLite persists an audit trail, vanilla JS provides zero-build frontend. LLM extracts facts only; deterministic business rules own scoring, state transitions, permissions and templates.

## Example payload
```json
{"submission_id":"demo-001","name":"Demo Founder","email":"demo@example.test","message":"I am the founder. Need a website, budget ₹100000, urgent this week."}
```
POST to /api/webhook/website. Instagram: POST /api/webhook/instagram with `{"event_id":"ig-001","sender":{"username":"demo","email":"demo@example.test"},"message":{"text":"Need an AI chatbot"}}`. Same event ID scoped by source replays safely. Email, phone (Indian last ten digits assumption) and Instagram handle are normalized; no fuzzy name matching. An identity conflict escalates for review rather than automatically merging records.

## Assumptions and safety
- A technology-service need is worth 35, stated budget 25, urgent timeline 25 (nonurgent 10), decision authority 15. Hot ≥75; Warm ≥35; Cold below 35, nonbusiness always Cold. Confidence below .65 or missing reachable contact escalates. This deliberately protects hot recall without letting the LLM directly score.
- At most three automated messages per person over the lifetime of the demo. Missing critical fields prompt up to two questions in one message. Unanswered clarifications after 48h retain conservative score and transfer to humans; schedule POST /api/maintenance/expire daily in deployment (no background scheduler in demo).
- Opt-out cancels pending outreach. Sensitive cases and obvious injection go to human review. Regex is defense-in-depth, not a comprehensive adversarial classifier. All outbound text uses approved templates with allowlisted service labels.
- Logged delivery is the default (no real person contacted). Optional DELIVERY_WEBHOOK_URL must implement idempotency using the provided action ID; a receiver that ignores it may duplicate messages after network uncertainty.
- Hot invitation requests preferred date/time and timezone. The demo records a simulated consultation request; no Meet link or claimed availability. Optional GOOGLE_ACCESS_TOKEN with Calendar events scope and GOOGLE_CALENDAR_ID creates an event with Meet conference request, idempotent event ID and attendee email. Organizer must verify calendar availability; conference creation may be pending. Live integration is untested here and requires OAuth credentials. [Calendar API reference](https://developers.google.com/workspace/calendar/api/v3/reference/events/insert).
- Local single-operator demo, no auth; never expose directly to the public internet or use real personal data. Before production add RBAC, signed webhooks, tenant isolation, retention policy, safe logging, encryption, background workers, trusted identity verification and an availability/confirmation flow. Names in free text may not be fully masked; regex masks emails/phones. SQLite write transaction spans extraction, trading throughput for simplicity. Production should keep transactions short.
- Retry LLM extraction/validation and repair three times, fail to Sales; CRM operational errors retry three times then write a metadata-only separate dead-letter JSONL; downstream sender retries three times and queues errors for humans. If the database and filesystem are both unavailable, an external durable queue is needed; original sender should replay with the same ID.
- Confidence is an extraction heuristic, not statistically calibrated; only synthetic development cases tested. No empirical business ROI claims.

## AI disclosure
ChatGPT was used to generate and revise source, synthetic examples, tests, UI, documentation and demo material; tests and evaluation were actually executed. The candidate must personally review the architecture, test it, run the live LLM evaluation and be ready to justify decisions. No fabricated measured LLM results, production credentials, customer data, or personal authorship claims.

## Demo
The companion LeadPilot_AI_Demo.mp4 is a captioned walkthrough of actual API outputs, not a live browser recording. Reproduce the trace: `python -m evaluation.demo_trace`. The browser executable was missing in the build environment; API and workflow tests passed, and JavaScript syntax was checked, but interactive rendering was not verified here.
