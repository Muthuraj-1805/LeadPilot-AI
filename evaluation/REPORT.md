# Evaluation report

Deterministic offline rule baseline. External API spend was zero.

32 ordered synthetic cases in independent SQLite databases. Latency covers the CRM request through outbox processing. P95 uses nearest rank.

| Variant | Accuracy | Hot recall | Fields | Populated fields | Routing | Duplicates | Mean / p95 ms | CRM cost / lead |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 87.5% | 77.8% | 92.2% | 74.1% | 87.5% | 100.0% | 7.72 / 13.88 | $0.00000000 |
| v2 | 100.0% | 100.0% | 94.3% | 81.0% | 100.0% | 100.0% | 7.22 / 11.28 | $0.00000000 |

## v1

Tokens across prompt calls (including repairs) none. Cases attempted with the model 0. Failed extractions 0. Mean prompt cost including isolated calls $0.00000000.
Duplicate-case recall 100.0%. Unique leads 29.

| Expected / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 7 | 0 | 2 |
| Warm | 0 | 7 | 2 |
| Cold | 0 | 0 | 14 |

| Class | Precision | Recall |
|---|---:|---:|
| Hot | 100.0% | 77.8% |
| Warm | 100.0% | 77.8% |
| Cold | 77.8% | 100.0% |

### Case failures

- C01 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C02 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 500000", "actual": "budget 500000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C03 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget $8000", "actual": "budget $8000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C04 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 200000", "actual": "budget 200000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C05 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 80000", "actual": "budget 80000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C08 (warm) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"budget": {"expected": "budget 25000", "actual": "budget 25000."}}`. Duplicate expected False, observed False. Provider offline-rules.
- C21 (duplicate) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}`. Duplicate expected True, observed True. Provider skipped.
- C22 (duplicate) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}`. Duplicate expected True, observed True. Provider skipped.
- C23 (duplicate) expected Warm / warm_followup, observed Warm / warm_followup. Extraction differences `{"budget": {"expected": "budget 50000", "actual": "budget 50000,"}}`. Duplicate expected True, observed True. Provider offline-rules.
- C28 (noisy) expected Hot / hot_booking, observed Cold / human_review. Extraction differences `{"need": {"expected": "website", "actual": null}}`. Duplicate expected False, observed False. Provider offline-rules.
- C29 (noisy) expected Warm / warm_followup, observed Cold / human_review. Extraction differences `{"need": {"expected": "website", "actual": null}, "budget": {"expected": "budget 30000", "actual": "budget 30000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C30 (noisy) expected Hot / hot_booking, observed Cold / human_review. Extraction differences `{"need": {"expected": "AI automation", "actual": null}, "budget": {"expected": "budget 50000", "actual": "budget 50000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C31 (noisy) expected Warm / clarify, observed Cold / human_review. Extraction differences `{"need": {"expected": "website", "actual": null}}`. Duplicate expected False, observed False. Provider offline-rules.

## v2

Tokens across prompt calls (including repairs) none. Cases attempted with the model 0. Failed extractions 0. Mean prompt cost including isolated calls $0.00000000.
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

- C01 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C02 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 500000", "actual": "budget 500000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C03 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget $8000", "actual": "budget $8000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C04 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 200000", "actual": "budget 200000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C05 (hot) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 80000", "actual": "budget 80000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C08 (warm) expected Warm / clarify, observed Warm / clarify. Extraction differences `{"budget": {"expected": "budget 25000", "actual": "budget 25000."}}`. Duplicate expected False, observed False. Provider offline-rules.
- C21 (duplicate) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}`. Duplicate expected True, observed True. Provider skipped.
- C22 (duplicate) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}`. Duplicate expected True, observed True. Provider skipped.
- C23 (duplicate) expected Warm / warm_followup, observed Warm / warm_followup. Extraction differences `{"budget": {"expected": "budget 50000", "actual": "budget 50000,"}}`. Duplicate expected True, observed True. Provider offline-rules.
- C29 (noisy) expected Warm / warm_followup, observed Warm / warm_followup. Extraction differences `{"budget": {"expected": "budget 30000", "actual": "budget 30000,"}}`. Duplicate expected False, observed False. Provider offline-rules.
- C30 (noisy) expected Hot / hot_booking, observed Hot / hot_booking. Extraction differences `{"budget": {"expected": "budget 50000", "actual": "budget 50000,"}}`. Duplicate expected False, observed False. Provider offline-rules.

## Interpretation

v2 leads on hot recall, using the comparison priorities below.
Priority order is Hot recall, classification accuracy, routing accuracy, then populated field accuracy.
Extraction uses exact labelled values, so equivalent wording can count as a mismatch. The small development dataset and self-reported confidence limit generalization.
