# Architecture and workflow
```mermaid
flowchart TD
    A[Instagram simulator] --> N[Normalize Event schema]
    B[Website form] --> N
    N --> D[SQLite identity and event uniqueness]
    D -->|exact replay| R[Read existing result]
    D --> G{Consent, identity and safety checks}
    G -->|opt-out| O[Suppress all outreach]
    G -->|conflict, sensitive or injection| H[Human review]
    G -->|human owner| H
    G -->|clear| L[Gemini, Groq or offline qualification extractor]
    L --> V{Pydantic valid?}
    V -->|retry and repair, max 3| L
    V -->|exhausted| E[Error queue]
    V -->|valid| C[Merge known qualification fields]
    C --> S[Compute score and confidence]
    S -->|low confidence or no contact| H
    S -->|Hot| T[Invite to Google Meet and ask preferred slot]
    T --> K[Record simulated request or Calendar event]
    S -->|Warm & missing fields| Q[Ask up to two questions]
    Q -->|reply| N
    Q -->|48h elapsed| H
    S -->|Warm qualified| F[Personalized template follow-up]
    S -->|Cold| P[Park]
    T --> U[Transactional outbox]
    F --> U
    Q --> U
    U -->|delivery fails 3 times| E
    E --> H
    O --> Z[CRM status and audit history]
    H --> Z
    K --> Z
    P --> Z
    U --> Z
    D -->|CRM retry exhausted| X[Metadata-only dead letter file]
```
The diagram abstracts the code's single transaction and subsequent delivery step. Identity and event keys are unique. The outbox is durable; response on replay reads existing state. Every automated action records a stable action ID, intended text, attempts and delivery mode. The human owner can accept/close an escalation; feedback is logged, not automatically trained on.

The event, identity, qualification, decision and outbox write commit as one transaction. Delivery happens after commit. Event replays can recover pending deliveries, and the receiver must honor the stable idempotency key to handle a network interruption after accepting a request. The system suppresses identical automated text for a lead and caps distinct automated messages at three.

SQLite and synchronous extraction make the local deployment easy to reproduce. Sustained traffic needs separate worker processes, durable delivery claims, verified aliases, authenticated operator and webhook endpoints, and shorter transaction scopes. The static application and API run on the same origin.
