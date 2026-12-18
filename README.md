# LeadPilot AI

Lead qualification and CRM for a small technology-services company. Prewise Digital AI Engineer (AI Workflows) take-home assignment.

![LeadPilot overview with synthetic Hot, Warm and Cold leads](docs/screenshots/overview.png)

## Run locally

Python 3.11 or later. The FastAPI process serves both the API and the static frontend.

**Windows PowerShell**

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.venv\Scripts\python -m uvicorn leadpilot.api:app --host 127.0.0.1 --port 8000
```

**macOS and Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n .env.example .env
.venv/bin/python -m uvicorn leadpilot.api:app --host 127.0.0.1 --port 8000
```

Open [LeadPilot](http://127.0.0.1:8000) or [interactive API docs](http://127.0.0.1:8000/docs). SQLite starts empty. Use **Capture lead** to seed a synthetic sample through either channel. Each sample creates a fresh event ID. Submitting again with that ID exercises replay.

## Live LLM configuration

The default `EXTRACTOR=offline` uses deterministic rules and needs no API key. Both Gemini and Groq adapters send redacted customer text and the selected versioned prompt to a schema-constrained REST API. Pydantic revalidates the response before the CRM can act.

| Variable | Values or default |
|---|---|
| `EXTRACTOR` | `offline` or `live` |
| `PROMPT_VERSION` | `v1` or `v2` for the CRM |
| `LLM_PROVIDER` | `gemini` (default), or `groq` |
| `LLM_MODEL` | Blank selects `gemini-3.5-flash-lite` or `openai/gpt-oss-20b` for the selected provider |
| `GEMINI_API_KEY` / `GROQ_API_KEY` | Set the selected key in the ignored `.env` or process environment |
| `LLM_TIER` | `free` or `paid` for cost estimates. Match the provider account tier |
| `EVAL_REQUEST_INTERVAL_SECONDS` | 7 seconds between cases by default. Adjust to fit project quota |
| `INPUT_USD_PER_MILLION` / `CACHED_INPUT_USD_PER_MILLION` / `OUTPUT_USD_PER_MILLION` | Optional rate overrides. Custom paid models require rates |

Set `EXTRACTOR=live` to run the CRM against the provider. The evaluation takes its own `--mode` switch. Free-tier availability depends on the provider, account, and quota. Use only synthetic data. See the [Gemini model and pricing](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite), [Groq structured outputs](https://console.groq.com/docs/structured-outputs), and [Groq rate limits](https://console.groq.com/docs/rate-limits).

## Tests and evaluation

```powershell
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python -m evaluation.run
.venv\Scripts\python -m evaluation.run --mode live
```

The optional browser check uses Microsoft Edge and its own Uvicorn process with temporary SQLite. Install Playwright with `.venv\Scripts\python -m pip install playwright`, then run `.venv\Scripts\python -m tests.browser_check`. Use `--screenshots docs/screenshots` to reproduce screenshots. See the [test record](docs/TEST_RESULTS.txt).

Both variants ingest the same [32 ordered synthetic cases](evaluation/dataset.json) with independent SQLite databases. The harness disables live delivery and Calendar. The live runner also invokes each prompt in isolation on synthetic events the CRM skips through safety or replay gates. The report distinguishes end-to-end latency and cost from the additional prompt calls.

- [Live Gemini report](evaluation/LIVE_REPORT.md) and [structured results](evaluation/live_results.json)
- [Offline report](evaluation/REPORT.md) and [offline JSON](evaluation/results.json)
- [Label review and measurement notes](evaluation/NOTES.md)

## Workflow and demo

Incoming events normalize into one schema. The CRM resolves identities and replay keys, gates opt-outs and sensitive messages, pulls explicit qualification facts, applies an auditable point rubric, and commits its decision and any outbound action together. A retryable outbox sends approved templates. A human can assume ownership or close an escalation.

- [Architecture](docs/ARCHITECTURE.md), [API](docs/API.md), [scoring rubric](docs/SCORING.md), and [versioned prompts and schemas](prompts/README.md)
- [Mini PRD](docs/PRD.md), [reflection](docs/REFLECTION.md), and [30-minute interview guide](docs/INTERVIEW.md)
- [3:22 browser walkthrough](docs/LeadPilot-browser-demo.mp4)
- [Demo script](docs/DEMO.md), [qualification screenshot](docs/screenshots/qualification.png), [evaluation screenshot](docs/screenshots/evaluation.png), and [mobile screenshot](docs/screenshots/mobile.png)

## Scope and production limitations

- The website and Instagram endpoints accept simulator payloads. Delivery is simulated unless `DELIVERY_WEBHOOK_URL` is configured. A real receiver must deduplicate the action ID supplied in the request header and body.
- A simulated consultation stores a preferred slot. The optional Google Calendar connector attempts a 30-minute event with a Meet request if `GOOGLE_ACCESS_TOKEN` and the target Calendar are configured. Organizer availability and conference readiness require separate confirmation. The live Calendar and delivery connectors were not tested with production credentials. [Calendar insert API](https://developers.google.com/workspace/calendar/api/v3/reference/events/insert)
- Local demo with synthetic data and no authentication. Deploying publicly requires authenticated operator access, signed webhooks, verified contact identities, rate limits, data retention controls, and a background worker. SQLite intentionally holds a write transaction during extraction and serializes local decisions. Message redaction covers common contact patterns. Arbitrary personal details in free text can still appear.
- Model fields and confidence remain estimates. Schema validation guarantees shape and bounded values. Rules catch known adversarial patterns, keep human-owned leads out of automation, enforce the message cap, and prevent the model from calling tools directly. Deployment requires a held-out evaluation for language coverage, confidence calibration, and additional adversarial cases.
- Run `POST /api/maintenance/expire` to escalate unanswered 48-hour clarifications. This local app has no scheduled worker.

## AI assistance disclosure

ChatGPT assisted with implementation, interface, synthetic tests, evaluation tooling, documentation, and the demo. Automated test results, browser captures, and evaluation artifacts are generated by their respective runners. The candidate should review the implementation and be prepared to explain the trade-offs in the interview.
