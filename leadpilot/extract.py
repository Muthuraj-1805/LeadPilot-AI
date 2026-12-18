import json, os, re, time, urllib.request
from pathlib import Path
from .schema import Qualification
ROOT=Path(__file__).resolve().parents[1]
def mask(s):
    s=re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', '[email]',str(s))
    return re.sub(r'(?<!\w)(?:\+?\d[\d ()-]{8,}\d)(?!\w)','[phone]',s)
def offline(message, variant):
    m=message.lower()
    terms = {'website':r'website|web site|web app|e-commerce|ecommerce','mobile app':r'mobile app|android|ios app','AI automation':r'\bai\b|chatbot|automation|workflow','cloud':r'cloud|devops|aws','software':r'software|crm|dashboard|backend'}
    if variant=='v2':
        terms.update({'website':terms['website']+r'|websit|சைட்|वेबसाइट','AI automation':terms['AI automation']+r'|automtion|ऑटोमेशन','mobile app':terms['mobile app']+r'|app chahiye'})
    need=next((k for k,v in terms.items() if re.search(v,m)),None)
    budget=re.search(r'(?:budget\s*(?:is|:|=|of)?\s*)(?:₹|rs\.?|inr|\$)?\s*\d[\d,.]*(?:\s*(?:lakh|lakhs|lpa|k|usd|rupees))?|(?:₹|\$)\s*\d[\d,.]*(?:\s*(?:lakh|k))?',m)
    timeline=re.search(r'\b(?:asap|urgent|this week|next week|this month|next month|within \d+ (?:days?|weeks?|months?)|in \d+ (?:days?|weeks?|months?)|today|tomorrow)\b',m)
    decision=True if re.search(r"\b(?:i am|i'm|im|as) (?:the |a )?(?:founder|owner|ceo|director|decision.maker)|\bi approve\b|\bmy company\b",m) else None
    if re.search(r'not (?:the )?decision.maker|need (?:my|our) manager',m): decision=False
    company=re.search(r'\bcompany:\s*([^,;.!\n]+)',message,re.I)
    location=re.search(r'\blocation:\s*([^,;.!\n]+)',message,re.I)
    out=bool(re.search(r'\b(?:internship|job vacancy|student|assignment|free course|sell you|crypto giveaway|spam)\b',m))
    browse=bool(re.search(r'just browsing|just curious|no plans|not buying|only exploring',m))
    intent='out_of_scope' if out else 'browsing' if browse else 'business' if need else 'unknown'
    lang='ta' if re.search(r'[\u0b80-\u0bff]',message) else 'hi' if re.search(r'[\u0900-\u097f]|chahiye',m) else 'en'
    confidence=.95 if out or browse else .45 if not need else .85 if (budget or timeline or decision) else .72
    return Qualification(need=need,budget=budget.group().strip() if budget else None,timeline=timeline.group() if timeline else None,decision_maker=decision,company=company.group(1).strip() if company else None,location=location.group(1).strip() if location else None,intent=intent,language=lang,confidence=confidence)
def extract(message, variant='v2', mode='offline'):
    if mode=='offline':
        return offline(message,variant), {'provider':'offline-rules','prompt':variant,'attempts':1,'usage':{},'cost_usd':0.0}
    key=os.getenv('OPENAI_API_KEY')
    if not key: raise RuntimeError('OPENAI_API_KEY missing')
    system=(ROOT/'prompts'/f'{variant}.txt').read_text()+'\nJSON schema: '+json.dumps(Qualification.model_json_schema())
    usage={'prompt_tokens':0,'completion_tokens':0}; last=''
    for attempt in range(1,4):
        try:
            payload={'model':os.getenv('OPENAI_MODEL','gpt-4o-mini'),'messages':[{'role':'system','content':system+ ('\nPrevious output invalid; return valid JSON only.' if attempt>1 else '')},{'role':'user','content':mask(message)}],'response_format':{'type':'json_object'},'temperature':0}
            req=urllib.request.Request('https://api.openai.com/v1/chat/completions',json.dumps(payload).encode(),{'Authorization':'Bearer '+key,'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=12) as r: data=json.load(r)
            for k in usage: usage[k]+=data.get('usage',{}).get(k,0)
            result=Qualification.model_validate_json(data['choices'][0]['message']['content'])
            rates=[os.getenv('INPUT_USD_PER_MILLION'),os.getenv('OUTPUT_USD_PER_MILLION')]
            cost=sum(usage[k]*float(rate)/1e6 for k,rate in zip(usage,rates)) if all(rates) else None
            return result,{'provider':payload['model'],'prompt':variant,'attempts':attempt,'usage':usage,'cost_usd':cost}
        except Exception as e:
            last=type(e).__name__
            if attempt<3: time.sleep(.2*attempt)
    raise RuntimeError('Extraction failed after 3 attempts: '+last)
