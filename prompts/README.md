# Versioned prompts and schemas

- `v1.txt` gives concise evidence and extraction instructions.
- `v2.txt` adds stronger guidance for confidence, ambiguous intent, multilingual text, and typos.
- `qualification.schema.json` describes the required response keys. Nullable fields carry explicit nulls and extra fields are rejected.
- `event.schema.json` describes the normalized intake event.

The CRM keeps system instructions separate from redacted customer text. Gemini receives a JSON response schema and Groq uses strict JSON Schema mode. Pydantic checks every result, and incomplete or malformed responses get up to three attempts with a repair instruction. Provider refusal and exhausted attempts go to Sales review.

The workflow collects contact details from structured channel fields and explicit contact labels in message text. Common contact details are masked before inference. The API response carries provider, model, prompt version, attempts, token usage and estimated cost. Scoring, status, tool access, and the outgoing template are controlled by the workflow.
