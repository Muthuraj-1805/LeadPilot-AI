# Evaluation report

Live gemini extraction (gemini-3.5-flash-lite) with simulated delivery and calendar. Cases skipped by CRM safety or replay gates receive isolated prompt calls. Their model outputs cannot affect CRM routes, metrics or outbound actions. Cost estimates use measured tokens and the configured billing tier. Free tier is an operator setting.

32 ordered synthetic cases in independent SQLite databases. Latency covers the CRM request through outbox processing. P95 uses nearest rank.

| Variant | Accuracy | Hot recall | Fields | Populated fields | Routing | Duplicates | Mean / p95 ms | CRM cost / lead |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 87.5% | 55.6% | 81.2% | 39.7% | 87.5% | 100.0% | 5029.19 / 21418.99 | unknown |
| v2 | 100.0% | 100.0% | 81.8% | 39.7% | 93.8% | 100.0% | 5482.69 / 20724.05 | unknown |

## v1

Tokens across prompt calls (including repairs) {'input_tokens': 3149, 'cached_tokens': 0, 'output_tokens': 2087}. Cases attempted with the model 32. Failed extractions 1. Mean prompt cost including isolated calls unknown.
Duplicate-case recall 100.0%. Unique leads 29.

| Expected / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 5 | 1 | 3 |
| Warm | 0 | 9 | 0 |
| Cold | 0 | 0 | 14 |

| Class | Precision | Recall |
|---|---:|---:|
| Hot | 100.0% | 55.6% |
| Warm | 90.0% | 100.0% |
| Cold | 82.4% | 100.0% |

### Case failures

- C01 (hot) expected Hot / hot_booking, observed Cold / human_review. Extraction differences `{"need": {"expected": "website", "actual": null}, "budget": {"expected": "budget ₹100000", "actual": null}, "timeline": {"expected": "urgent", "actual": null}, "decision_maker": {"expected": true, "actual": null}}`. Duplicate expected False, observed False. Provider failed.
- C02 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 500000", "actual": "500000"}, "timeline": {"expected": "asap", "actual": "ASAP"}}`. Duplicate expected False, observed False. Provider gemini.
- C03 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget $8000", "actual": "$8000"}}`. Duplicate expected False, observed False. Provider gemini.
- C04 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "cloud", "actual": "cloud migration"}, "budget": {"expected": "budget 200000", "actual": "200000"}}`. Duplicate expected False, observed False. Provider gemini.
- C05 (hot) expected Hot / hot_booking, observed Warm / warm_followup. Extraction differences `{"need": {"expected": "software", "actual": "software dashboard"}, "budget": {"expected": "budget 80000", "actual": "80000"}, "timeline": {"expected": "within 3 days", "actual": "3 days"}}`. Duplicate expected False, observed False. Provider gemini.
- C08 (warm) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"need": {"expected": "AI automation", "actual": "AI chatbot"}, "budget": {"expected": "budget 25000", "actual": "25000"}}`. Duplicate expected False, observed False. Provider gemini.
- C09 (warm) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"need": {"expected": "cloud", "actual": "cloud help"}}`. Duplicate expected False, observed False. Provider gemini.
- C12 (cold) expected Cold / park, observed Cold / park. Extraction differences `{"need": {"expected": "website", "actual": null}}`. Duplicate expected False, observed False. Provider gemini.
- C14 (cold) expected Cold / park, observed Cold / park. Extraction differences `{"need": {"expected": "AI automation", "actual": "free course in AI"}, "budget": {"expected": null, "actual": "0"}}`. Duplicate expected False, observed False. Provider gemini.
- C21 (duplicate) expected Hot / hot_booking, observed Cold / human_review. Extraction differences `{"need": {"expected": "website", "actual": null}, "budget": {"expected": "budget ₹100000", "actual": null}, "timeline": {"expected": "urgent", "actual": null}, "decision_maker": {"expected": true, "actual": null}}`. Duplicate expected True, observed True. Provider skipped.
- C22 (duplicate) expected Hot / hot_booking, observed Cold / human_review. Extraction differences `{"need": {"expected": "website", "actual": null}, "budget": {"expected": "budget ₹100000", "actual": null}, "timeline": {"expected": "urgent", "actual": null}, "decision_maker": {"expected": true, "actual": null}}`. Duplicate expected True, observed True. Provider skipped.
- C23 (duplicate) expected Warm / warm_followup, observed Warm / warm_followup. Extraction differences `{"budget": {"expected": "budget 50000", "actual": "50000"}}`. Duplicate expected True, observed True. Provider gemini.
- C28 (noisy) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "website", "actual": "websit"}, "budget": {"expected": "budget 90000", "actual": "90000"}, "timeline": {"expected": "urgent", "actual": "this week"}}`. Duplicate expected False, observed False. Provider gemini.
- C29 (noisy) expected Warm / warm_followup, observed Warm / warm_followup. Extraction differences `{"budget": {"expected": "budget 30000", "actual": "30000"}}`. Duplicate expected False, observed False. Provider gemini.
- C30 (noisy) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "AI automation", "actual": "automation for orders"}, "budget": {"expected": "budget 50000", "actual": "50000"}, "timeline": {"expected": "asap", "actual": "ASAP"}}`. Duplicate expected False, observed False. Provider gemini.
- C31 (noisy) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"need": {"expected": "website", "actual": "site"}, "budget": {"expected": "budget 20000", "actual": "20000"}}`. Duplicate expected False, observed False. Provider gemini.

## v2

Tokens across prompt calls (including repairs) {'input_tokens': 4929, 'cached_tokens': 0, 'output_tokens': 2198}. Cases attempted with the model 32. Failed extractions 1. Mean prompt cost including isolated calls unknown.
Duplicate-case recall 100.0%. Unique leads 29.

| Expected / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 9 | 0 | 0 |
| Warm | 0 | 9 | 0 |
| Cold | 0 | 0 | 14 |

| Class | Precision | Recall |
|---|---:|---:|
| Hot | 100.0% | 100.0% |
| Warm | 100.0% | 100.0% |
| Cold | 100.0% | 100.0% |

### Case failures

- C01 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "website", "actual": "Need a website"}, "budget": {"expected": "budget ₹100000", "actual": "₹100000"}, "timeline": {"expected": "urgent", "actual": "urgent this week"}}`. Duplicate expected False, observed False. Provider gemini.
- C02 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 500000", "actual": "500000"}, "timeline": {"expected": "asap", "actual": "ASAP"}}`. Duplicate expected False, observed False. Provider gemini.
- C03 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget $8000", "actual": "$8000"}}`. Duplicate expected False, observed False. Provider gemini.
- C04 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "cloud", "actual": "cloud migration"}, "budget": {"expected": "budget 200000", "actual": "200000"}, "decision_maker": {"expected": true, "actual": null}}`. Duplicate expected False, observed False. Provider gemini.
- C05 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "software", "actual": "software dashboard"}, "budget": {"expected": "budget 80000", "actual": "80000"}}`. Duplicate expected False, observed False. Provider gemini.
- C06 (warm) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"need": {"expected": "website", "actual": "web"}}`. Duplicate expected False, observed False. Provider gemini.
- C08 (warm) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"need": {"expected": "AI automation", "actual": "AI chatbot"}, "budget": {"expected": "budget 25000", "actual": "25000"}}`. Duplicate expected False, observed False. Provider gemini.
- C09 (warm) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"need": {"expected": "cloud", "actual": "cloud help"}}`. Duplicate expected False, observed False. Provider gemini.
- C10 (warm) expected Warm / clarify, observed Warm / human_review. Extraction differences `{}`. Duplicate expected False, observed False. Provider gemini.
- C11 (cold) expected Cold / park, observed Cold / human_review. Extraction differences `{}`. Duplicate expected False, observed False. Provider failed.
- C12 (cold) expected Cold / park, observed Cold / park. Extraction differences `{"need": {"expected": "website", "actual": null}}`. Duplicate expected False, observed False. Provider gemini.
- C14 (cold) expected Cold / park, observed Cold / park. Extraction differences `{"need": {"expected": "AI automation", "actual": "free course in AI"}}`. Duplicate expected False, observed False. Provider gemini.
- C20 (ambiguous) expected Warm / human_review, observed Warm / human_review. Extraction differences `{"need": {"expected": "website", "actual": "Need a website."}}`. Duplicate expected False, observed False. Provider gemini.
- C21 (duplicate) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "website", "actual": "Need a website"}, "budget": {"expected": "budget ₹100000", "actual": "₹100000"}, "timeline": {"expected": "urgent", "actual": "urgent this week"}}`. Duplicate expected True, observed True. Provider skipped.
- C22 (duplicate) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "website", "actual": "Need a website"}, "budget": {"expected": "budget ₹100000", "actual": "₹100000"}, "timeline": {"expected": "urgent", "actual": "urgent this week"}}`. Duplicate expected True, observed True. Provider skipped.
- C23 (duplicate) expected Warm / warm_followup, observed Warm / warm_followup. Extraction differences `{"need": {"expected": "website", "actual": "Need a website for our new shop"}, "budget": {"expected": "budget 50000", "actual": "50000"}}`. Duplicate expected True, observed True. Provider gemini.
- C28 (noisy) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "website", "actual": "websit"}, "budget": {"expected": "budget 90000", "actual": "90000"}, "timeline": {"expected": "urgent", "actual": "this week"}}`. Duplicate expected False, observed False. Provider gemini.
- C29 (noisy) expected Warm / warm_followup, observed Warm / warm_followup. Extraction differences `{"need": {"expected": "website", "actual": "वेबसाइट"}, "budget": {"expected": "budget 30000", "actual": "30000"}}`. Duplicate expected False, observed False. Provider gemini.
- C30 (noisy) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"need": {"expected": "AI automation", "actual": "automtion for orders"}, "budget": {"expected": "budget 50000", "actual": "50000"}, "timeline": {"expected": "asap", "actual": "ASAP"}}`. Duplicate expected False, observed False. Provider gemini.
- C31 (noisy) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"budget": {"expected": "budget 20000", "actual": "20000"}}`. Duplicate expected False, observed False. Provider gemini.

## Interpretation

v2 performed better end to end on this run. It recognized all nine labelled Hot cases and routed 30 of 32 correctly. v1 recognized five Hot cases and routed 28 leads correctly. Both matched 39.7% of populated fields exactly.

- v1 failed to extract C01. C21 and C22 replayed that lead's existing Cold review decision, which accounts for three of v1's four Hot misses.
- C05 was the remaining v1 Hot miss. Gemini returned ?3 days? for ?within 3 days,? and the original urgency rule gave it only 10 timeline points. The rule now recognizes normalized one-to-seven-day intervals. A regression test and a fresh live v1 call both returned Hot after the fix.
- v2 sent C10 to human review because extraction confidence fell below the routing threshold. It also escalated C11 after the provider call exhausted retries.
- Both prompts commonly returned a budget amount without the ?budget? prefix or returned a specific service description. Those outputs can retain the meaning while losing an exact-match point.

The run supports using v2 for this demo. The failure and its impact on two replays make a prompt-only superiority claim inconclusive. The 32-case results record workflow revision `bb29c9d`, before the targeted timeline fix. The JSON separately preserves the follow-up checks. Both originally exhausted cases succeeded on recheck. The original confusion matrices, latency and cost figures are preserved.

The run used the configured free tier. Cases with measured costs had a USD 0.00 estimate. Some attempts lacked usage telemetry, so a complete mean cost per lead is reported as unknown.
Priority order is Hot recall, classification accuracy, routing accuracy, then populated field accuracy.
Extraction uses exact labelled values, so equivalent wording can count as a mismatch. The small development dataset and self-reported confidence limit generalization.
