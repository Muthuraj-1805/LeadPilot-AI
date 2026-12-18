"""Measure the ordered CRM journey and both extraction variants on synthetic cases."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import tempfile
import time

from leadpilot.extract import ExtractionError, extract, pricing, provider_settings
from leadpilot.workflow import CRM, normalize, redact_message

ROOT = Path(__file__).parent
CLASSES = ('Hot', 'Warm', 'Cold')


def fraction(numerator, denominator):
    return numerator / denominator if denominator else None


def run(cases, variant, mode, interval=0):
    results = []
    with tempfile.TemporaryDirectory() as folder:
        crm = CRM(Path(folder) / 'eval.sqlite', mode, variant)
        for case in cases:
            if interval:
                time.sleep(interval)
            print(f'{variant} {case["id"]}', flush=True) if mode == 'live' else None
            person = case['person']
            contact = {'name': person, 'email': None if person == 'NO_CONTACT' else f'{person}@example.test'}
            if case['source'] == 'website':
                payload = contact | {'submission_id': case['event_id'], 'message': case['message']}
            else:
                payload = {'event_id': case['event_id'], 'sender': contact, 'message': {'text': case['message']}}
            event = normalize(case['source'], payload)
            started = time.perf_counter()
            lead = crm.ingest(event)
            elapsed = (time.perf_counter() - started) * 1000
            pipeline = lead['metrics']
            observation = pipeline
            shadow = mode == 'live' and not pipeline.get('model')
            if shadow:
                # Run both prompts on the skipped synthetic inputs without routing or delivery.
                try:
                    _, observation = extract(redact_message(case['message']), variant, mode)
                except ExtractionError as error:
                    observation = error.metrics
            expected = case['expected_fields']
            fields = lead['qualification']
            mismatches = {key: {'expected': value, 'actual': fields.get(key)}
                          for key, value in expected.items() if value != fields.get(key)}
            results.append({
                'id': case['id'], 'category': case['category'], 'expected_score': case['expected_score'],
                'score': lead['score'], 'expected_route': case['expected_route'], 'route': lead['route'],
                'field_correct': len(expected) - len(mismatches), 'field_total': len(expected),
                'populated_field_total': sum(value is not None for value in expected.values()),
                'populated_field_correct': sum(value is not None and fields.get(key) == value
                                               for key, value in expected.items()),
                'field_mismatches': mismatches, 'duplicate_expected': case['expected_duplicate'],
                'duplicate_actual': lead['duplicate_identity'], 'duplicate_event': lead['duplicate_event'],
                'ms': elapsed, 'cost_usd': pipeline.get('cost_usd', 0.0),
                'provider': pipeline.get('provider', 'skipped'), 'prompt_observation': observation,
                'isolated_prompt_call': shadow,
            })
        unique = len(crm.list())
    n = len(results)
    matrix = {actual: {predicted: sum(r['expected_score'] == actual and r['score'] == predicted
                                    for r in results) for predicted in CLASSES} for actual in CLASSES}
    per_class = {label: {
        'precision': fraction(matrix[label][label], sum(matrix[a][label] for a in CLASSES)),
        'recall': fraction(matrix[label][label], sum(matrix[label].values())),
    } for label in CLASSES}
    usage = Counter()
    for row in results:
        usage.update(row['prompt_observation'].get('usage', {}))
    costs = [r['cost_usd'] for r in results]
    prompt_costs = [r['prompt_observation'].get('cost_usd', 0.0) for r in results]
    return {
        'variant': variant, 'accuracy': sum(r['expected_score'] == r['score'] for r in results) / n,
        'confusion': matrix, 'per_class': per_class, 'hot_recall': per_class['Hot']['recall'],
        'routing_accuracy': sum(r['expected_route'] == r['route'] for r in results) / n,
        'field_accuracy': fraction(sum(r['field_correct'] for r in results), sum(r['field_total'] for r in results)),
        'populated_field_accuracy': fraction(sum(r['populated_field_correct'] for r in results),
                                             sum(r['populated_field_total'] for r in results)),
        'duplicate_accuracy': sum(r['duplicate_expected'] == r['duplicate_actual'] for r in results) / n,
        'duplicate_case_accuracy': fraction(sum(r['duplicate_actual'] for r in results if r['duplicate_expected']),
                                            sum(r['duplicate_expected'] for r in results)),
        'mean_ms': statistics.mean(r['ms'] for r in results),
        'p95_ms': sorted(r['ms'] for r in results)[math.ceil(.95 * n) - 1],
        'mean_cost_usd': None if None in costs else statistics.mean(costs),
        'mean_prompt_cost_usd': None if None in prompt_costs else statistics.mean(prompt_costs),
        'usage': dict(usage), 'prompt_failures': sum(r['prompt_observation'].get('provider') == 'failed' for r in results),
        'prompt_cases': sum(bool(r['prompt_observation'].get('model')) for r in results),
        'unique_leads': unique, 'cases': results,
    }


def percent(value):
    return '—' if value is None else f'{value:.1%}'


def usd(value):
    return 'unknown' if value is None else f'${value:.8f}'


def report(output):
    lines = ['# Evaluation report', '', output['note'], '',
             f"{output['dataset_size']} ordered synthetic cases in independent SQLite databases. "
             'Latency covers the CRM request through outbox processing. P95 uses nearest rank.',
             '', '| Variant | Accuracy | Hot recall | Fields | Populated fields | Routing | Duplicates | Mean / p95 ms | CRM cost / lead |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for run in output['runs']:
        scores = [percent(run[k]) for k in ('accuracy','hot_recall','field_accuracy','populated_field_accuracy',
                                             'routing_accuracy','duplicate_accuracy')]
        lines.append('| ' + ' | '.join([run['variant'], *scores, f"{run['mean_ms']:.2f} / {run['p95_ms']:.2f}",
                                      usd(run['mean_cost_usd'])]) + ' |')
        # Detailed tables are appended below the comparison.
    for run in output['runs']:
        lines.extend(['', f"## {run['variant']}", '',
                      f"Tokens across prompt calls (including repairs) {run['usage'] or 'none'}. "
                      f"Cases attempted with the model {run['prompt_cases']}. Failed extractions {run['prompt_failures']}. "
                      f"Mean prompt cost including isolated calls {usd(run['mean_prompt_cost_usd'])}.",
                      f"Duplicate-case recall {percent(run['duplicate_case_accuracy'])}. "
                      f"Unique leads {run['unique_leads']}.", '',
                      '| Expected / predicted | Hot | Warm | Cold |', '|---|---:|---:|---:|'])
        for label in CLASSES:
            lines.append('| ' + ' | '.join([label, *(str(run['confusion'][label][p]) for p in CLASSES)]) + ' |')
        lines.extend(['', '| Class | Precision | Recall |', '|---|---:|---:|'])
        for label, metrics in run['per_class'].items():
            lines.append(f"| {label} | {percent(metrics['precision'])} | {percent(metrics['recall'])} |")
        lines.extend(['', '### Case failures', ''])
        for row in run['cases']:
            if (row['expected_score'] != row['score'] or row['expected_route'] != row['route']
                    or row['field_mismatches'] or row['duplicate_expected'] != row['duplicate_actual']
                    or row['prompt_observation'].get('provider') == 'failed'):
                lines.append(f"- {row['id']} ({row['category']}) expected {row['expected_score']} / {row['expected_route']}, "
                             f"observed {row['score']} / {row['route']}. Extraction differences "
                             f"`{json.dumps(row['field_mismatches'], ensure_ascii=False)}`. "
                             f"Duplicate expected {row['duplicate_expected']}, observed {row['duplicate_actual']}. "
                             f"Provider {row['provider']}.")
    a, b = output['runs']
    metrics = ('hot_recall', 'accuracy', 'routing_accuracy', 'populated_field_accuracy')
    ranks = [tuple(r[k] or 0 for k in metrics) for r in (a, b)]
    pivot = next((k.replace('_', ' ') for k, x, y in zip(metrics,*ranks) if x != y), None)
    if any(r['prompt_failures'] for r in (a,b)):
        interpretation = 'A prompt winner is inconclusive because provider failures affected this run.'
    elif pivot:
        winner = b if ranks[1] > ranks[0] else a
        interpretation = f"{winner['variant']} leads on {pivot}, using the comparison priorities below."
    else:
        interpretation = 'Both variants tie on Hot recall, score accuracy, routing, and populated field accuracy.'
    lines.extend(['', '## Interpretation', '', interpretation,
                  'Priority order is Hot recall, classification accuracy, routing accuracy, then populated field accuracy.',
                  'Extraction uses exact labelled values, so equivalent wording can count as a mismatch. '
                  'The small development dataset and self-reported confidence limit generalization.'])
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['offline', 'live'], default='offline')
    mode = parser.parse_args().mode
    provider = model = None
    interval = 0
    if mode == 'live':
        provider, model, key_name = provider_settings()
        if not os.getenv(key_name):
            parser.error(f'Configure {key_name} in the environment or ignored .env for live evaluation')
        interval = float(os.getenv('EVAL_REQUEST_INTERVAL_SECONDS', '7'))
        if not math.isfinite(interval) or interval < 0:
            parser.error('EVAL_REQUEST_INTERVAL_SECONDS must be finite and nonnegative')
        rates = pricing(provider, model)
        if any(rate is None for rate in rates):
            parser.error('Configure input, cached input and output rates for the selected model')
        try:
            extract('Synthetic preflight: Need a website.', 'v1', 'live')
        except ExtractionError as error:
            parser.error(str(error))
    for key in ('DELIVERY_WEBHOOK_URL', 'GOOGLE_ACCESS_TOKEN'):
        os.environ.pop(key, None)
    raw = (ROOT / 'dataset.json').read_bytes()
    cases = json.loads(raw)
    output = {
        'mode': mode, 'model': model, 'provider': provider, 'tier': os.getenv('LLM_TIER', 'free') if provider else None, 'dataset_size': len(cases),
        'dataset_sha256': hashlib.sha256(raw).hexdigest(),
        'note': ('Deterministic offline rule baseline. External API spend was zero.'
                 if mode == 'offline' else
                 f'Live {provider} extraction ({model}) with simulated delivery and calendar. Cases skipped by CRM safety or replay gates '
                 'receive isolated prompt calls. Their model outputs cannot affect CRM routes, metrics or outbound actions. '
                 'Cost estimates use measured tokens and the configured billing tier. Free tier is an operator setting.'),
        'runs': [run(cases, variant, mode, interval) for variant in ('v1', 'v2')],
    }
    result_file, report_file = ('results.json', 'REPORT.md') if mode == 'offline' else ('live_results.json', 'LIVE_REPORT.md')
    (ROOT / result_file).write_text(json.dumps(output, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    readable = report(output)
    (ROOT / report_file).write_text(readable, encoding='utf-8')
    print('\n'.join(readable.splitlines()[0:9]))


if __name__ == '__main__':
    main()
