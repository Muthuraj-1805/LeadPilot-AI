"""Run same ordered cases in isolated DBs; no live delivery or calendar side effects."""
import argparse, json, os, statistics, tempfile, time
from pathlib import Path
from leadpilot.workflow import CRM, normalize
ROOT=Path(__file__).parent
CLASSES=['Hot','Warm','Cold']
def run(cases,variant,mode):
    with tempfile.TemporaryDirectory() as folder:
        crm=CRM(folder+'/eval.sqlite',mode,variant)
        seen={}; results=[]
        for c in cases:
            person=c['person']; email=None if person=='NO_CONTACT' else person+'@example.test'
            p={'name':person,'email':email,'message':c['message'],'submission_id':c['event_id']} if c['source']=='website' else {'event_id':c['event_id'],'sender':{'name':person,'email':email},'message':{'text':c['message']}}
            event=normalize(c['source'],p); t=time.perf_counter(); r=crm.ingest(event); ms=(time.perf_counter()-t)*1000
            field=r['qualification']; expected=c['expected_fields']; correct=sum(field.get(k)==v for k,v in expected.items())
            dup=(r['id']==seen.get(person)) if person in seen else False;seen[person]=r['id']
            results.append({'id':c['id'],'category':c['category'],'expected_score':c['expected_score'],'score':r['score'],'expected_route':c['expected_route'],'route':r['route'],'field_correct':correct,'field_total':len(expected),'field_mismatches':{k:{'expected':v,'actual':field.get(k)} for k,v in expected.items() if field.get(k)!=v},'duplicate_expected':c['expected_duplicate'],'duplicate_actual':dup,'duplicate_event':r['duplicate_event'],'ms':ms,'cost_usd':r['metrics'].get('cost_usd',0.0),'provider':r['metrics'].get('provider','not_called')})
        n=len(results); matrix={a:{b:sum(x['expected_score']==a and x['score']==b for x in results) for b in CLASSES} for a in CLASSES}
        pr={}
        for c in CLASSES:
            tp=matrix[c][c]; predicted=sum(matrix[a][c] for a in CLASSES); actual=sum(matrix[c].values());pr[c]={'precision':tp/predicted if predicted else 0,'recall':tp/actual if actual else 0}
        costs=[x['cost_usd'] for x in results]
        return dict(variant=variant,accuracy=sum(x['score']==x['expected_score'] for x in results)/n,confusion=matrix,per_class=pr,hot_recall=pr['Hot']['recall'],routing_accuracy=sum(x['route']==x['expected_route'] for x in results)/n,field_accuracy=sum(x['field_correct'] for x in results)/sum(x['field_total'] for x in results),duplicate_accuracy=sum(x['duplicate_expected']==x['duplicate_actual'] for x in results)/n,duplicate_case_accuracy=sum(x['duplicate_actual'] for x in results if x['duplicate_expected'])/sum(x['duplicate_expected'] for x in results),mean_ms=statistics.mean(x['ms'] for x in results),p95_ms=sorted(x['ms'] for x in results)[int(.95*(n-1))],mean_cost_usd=None if None in costs else statistics.mean(costs),unique_leads=len(crm.list()),cases=results)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['offline','live'],default='offline');a=p.parse_args()
    if a.mode=='live' and not os.getenv('OPENAI_API_KEY'):p.error('OPENAI_API_KEY required for live evaluation')
    for k in ('DELIVERY_WEBHOOK_URL','GOOGLE_ACCESS_TOKEN'):os.environ.pop(k,None)
    cases=json.loads((ROOT/'dataset.json').read_text())
    output={'mode':a.mode,'note':'Offline rule variants are a fallback baseline, not measured LLM prompt performance.' if a.mode=='offline' else 'Live model prompt comparison; delivery and calendar simulated. Costs require configured rates.','dataset_size':len(cases),'runs':[run(cases,v,a.mode) for v in ('v1','v2')]}
    path=ROOT/('results.json' if a.mode=='offline' else 'live_results.json');path.write_text(json.dumps(output,indent=2,ensure_ascii=False))
    lines=['# Evaluation report','',output['note'],f"\n{len(cases)} hand-authored synthetic cases; both variants use identical ordered inputs and separate clean SQLite databases. Confusion: rows actual, columns predicted.",'','| Variant | Score accuracy | Hot recall | Extraction | Routing | Duplicate cases | Mean ms | P95 ms | Cost/lead USD |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in output['runs']:
        lines.append(f"| {r['variant']} | {r['accuracy']:.1%} | {r['hot_recall']:.1%} | {r['field_accuracy']:.1%} | {r['routing_accuracy']:.1%} | {r['duplicate_case_accuracy']:.1%} | {r['mean_ms']:.2f} | {r['p95_ms']:.2f} | {r['mean_cost_usd']} |")
    for r in output['runs']:
        lines.extend(['',f"## {r['variant']} confusion matrix", '| Actual / predicted | Hot | Warm | Cold |','|---|---:|---:|---:|'])
        for k,row in r['confusion'].items():lines.append('| '+k+' | '+' | '.join(str(row[c]) for c in CLASSES)+' |')
        lines.extend(['','| Class | Precision | Recall |','|---|---:|---:|'])
        for k,x in r['per_class'].items(): lines.append(f"| {k} | {x['precision']:.1%} | {x['recall']:.1%} |")
        lines.extend(['','### Failure analysis'])
        for x in r['cases']:
            if x['expected_score']!=x['score'] or x['expected_route']!=x['route'] or x['field_mismatches']:
                lines.append(f"- {x['id']} ({x['category']}): score {x['expected_score']} → {x['score']}; route {x['expected_route']} → {x['route']}; extraction differences: {json.dumps(x['field_mismatches'],ensure_ascii=False)}.")
    lines.extend(['','## Interpretation','v2 extends the offline vocabulary for typo and multilingual recognition. Choose it if measured hot recall and accuracy improve; both variants retain identical guardrails and scoring. The synthetic, development-tuned sample is not a real-world held-out benchmark. Confidence is heuristic, not calibrated. Live v1/v2 prompt results require an API key; no live accuracy, latency or cost is claimed. Field accuracy counts exact normalized matches, including nulls; it may overstate accuracy on sparse messages. Time includes SQLite and simulated delivery, not network latency.'])
    (ROOT/('REPORT.md' if a.mode=='offline' else 'LIVE_REPORT.md')).write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines[:8]))
if __name__=='__main__':main()
