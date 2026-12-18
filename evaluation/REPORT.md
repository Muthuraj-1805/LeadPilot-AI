# Evaluation report

Offline rule variants are a fallback baseline, not measured LLM prompt performance.

32 hand-authored synthetic cases; both variants use identical ordered inputs and separate clean SQLite databases. Confusion: rows actual, columns predicted.

| Variant | Score accuracy | Hot recall | Extraction | Routing | Duplicate cases | Mean ms | P95 ms | Cost/lead USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 87.5% | 77.8% | 92.2% | 87.5% | 100.0% | 1.05 | 1.23 | 0.0 |
| v2 | 100.0% | 100.0% | 94.3% | 100.0% | 100.0% | 1.08 | 1.37 | 0.0 |

## v1 confusion matrix
| Actual / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 7 | 0 | 2 |
| Warm | 0 | 7 | 2 |
| Cold | 0 | 0 | 14 |

| Class | Precision | Recall |
|---|---:|---:|
| Hot | 100.0% | 77.8% |
| Warm | 100.0% | 77.8% |
| Cold | 77.8% | 100.0% |

### Failure analysis
- C01 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}.
- C02 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget 500000", "actual": "budget 500000,"}}.
- C03 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget $8000", "actual": "budget $8000,"}}.
- C04 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget 200000", "actual": "budget 200000,"}}.
- C05 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget 80000", "actual": "budget 80000,"}}.
- C08 (warm): score Warm → Warm; route clarify → clarify; extraction differences: {"budget": {"expected": "budget 25000", "actual": "budget 25000."}}.
- C21 (duplicate): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}.
- C22 (duplicate): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}.
- C23 (duplicate): score Warm → Warm; route warm_followup → warm_followup; extraction differences: {"budget": {"expected": "budget 50000", "actual": "budget 50000,"}}.
- C28 (noisy): score Hot → Cold; route hot_booking → human_review; extraction differences: {"need": {"expected": "website", "actual": null}}.
- C29 (noisy): score Warm → Cold; route warm_followup → human_review; extraction differences: {"need": {"expected": "website", "actual": null}, "budget": {"expected": "budget 30000", "actual": "budget 30000,"}}.
- C30 (noisy): score Hot → Cold; route hot_booking → human_review; extraction differences: {"need": {"expected": "AI automation", "actual": null}, "budget": {"expected": "budget 50000", "actual": "budget 50000,"}}.
- C31 (noisy): score Warm → Cold; route clarify → human_review; extraction differences: {"need": {"expected": "website", "actual": null}}.

## v2 confusion matrix
| Actual / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 9 | 0 | 0 |
| Warm | 0 | 9 | 0 |
| Cold | 0 | 0 | 14 |

| Class | Precision | Recall |
|---|---:|---:|
| Hot | 100.0% | 100.0% |
| Warm | 100.0% | 100.0% |
| Cold | 100.0% | 100.0% |

### Failure analysis
- C01 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}.
- C02 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget 500000", "actual": "budget 500000,"}}.
- C03 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget $8000", "actual": "budget $8000,"}}.
- C04 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget 200000", "actual": "budget 200000,"}}.
- C05 (hot): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget 80000", "actual": "budget 80000,"}}.
- C08 (warm): score Warm → Warm; route clarify → clarify; extraction differences: {"budget": {"expected": "budget 25000", "actual": "budget 25000."}}.
- C21 (duplicate): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}.
- C22 (duplicate): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget ₹100000", "actual": "budget ₹100000,"}}.
- C23 (duplicate): score Warm → Warm; route warm_followup → warm_followup; extraction differences: {"budget": {"expected": "budget 50000", "actual": "budget 50000,"}}.
- C29 (noisy): score Warm → Warm; route warm_followup → warm_followup; extraction differences: {"budget": {"expected": "budget 30000", "actual": "budget 30000,"}}.
- C30 (noisy): score Hot → Hot; route hot_booking → hot_booking; extraction differences: {"budget": {"expected": "budget 50000", "actual": "budget 50000,"}}.

## Interpretation
v2 extends the offline vocabulary for typo and multilingual recognition. Choose it if measured hot recall and accuracy improve; both variants retain identical guardrails and scoring. The synthetic, development-tuned sample is not a real-world held-out benchmark. Confidence is heuristic, not calibrated. Live v1/v2 prompt results require an API key; no live accuracy, latency or cost is claimed. Field accuracy counts exact normalized matches, including nulls; it may overstate accuracy on sparse messages. Time includes SQLite and simulated delivery, not network latency.
