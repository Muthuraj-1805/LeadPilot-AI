import json, math, os, re, time, urllib.error, urllib.request
from urllib.parse import quote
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
PROVIDERS = {
    'gemini': ('gemini-3.5-flash-lite', 'GEMINI_API_KEY'),
    'groq': ('openai/gpt-oss-20b', 'GROQ_API_KEY'),
}
RATE_NAMES = ('INPUT_USD_PER_MILLION', 'CACHED_INPUT_USD_PER_MILLION', 'OUTPUT_USD_PER_MILLION')
PAID_RATES = {('gemini', 'gemini-3.5-flash-lite'): (.30, .03, 2.50),
              ('groq', 'openai/gpt-oss-20b'): (.17, .09, .36)}


def provider_settings():
    provider = os.getenv('LLM_PROVIDER', 'gemini')
    if provider not in PROVIDERS:
        raise ValueError('LLM_PROVIDER must be gemini or groq')
    default, key_name = PROVIDERS[provider]
    return provider, os.getenv('LLM_MODEL') or default, key_name


def pricing(provider, model):
    tier = os.getenv('LLM_TIER', 'free')
    if tier not in ('free', 'paid'):
        raise ValueError('LLM_TIER must be free or paid')
    defaults = (0., 0., 0.) if tier == 'free' else PAID_RATES.get((provider, model), (None, None, None))
    rates = tuple(float(os.environ[k]) if os.getenv(k) else default
                  for k, default in zip(RATE_NAMES, defaults))
    if any(rate is not None and (not math.isfinite(rate) or rate < 0) for rate in rates):
        raise ValueError('Token rates must be finite and nonnegative')
    return rates


def structured_schema():
    schema = Qualification.model_json_schema()
    schema['required'] = list(schema['properties'])
    for field in schema['properties'].values():
        field.pop('default', None)
    return schema


class ExtractionError(RuntimeError):
    def __init__(self, message, metrics):
        super().__init__(message)
        self.metrics = metrics


def provider_request(provider, model, key, prompt, message, schema):
    headers = {'Content-Type': 'application/json'}
    if provider == 'gemini':
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{quote(model, safe="")}:generateContent'
        headers['x-goog-api-key'] = key
        # Gemini's JSON Schema subset uses nullable type arrays rather than Pydantic anyOf.
        properties = {}
        for name, field in schema['properties'].items():
            field = {k: v for k, v in field.items() if k != 'title'}
            if 'anyOf' in field:
                field['type'] = [option['type'] for option in field.pop('anyOf')]
            properties[name] = field
        payload = {
            'systemInstruction': {'parts': [{'text': prompt}]},
            'contents': [{'role': 'user', 'parts': [{'text': message}]}],
            'generationConfig': {
                'responseMimeType': 'application/json',
                'responseJsonSchema': {**schema, 'properties': properties},
                'maxOutputTokens': 2048,
            },
        }
    else:
        url = 'https://api.groq.com/openai/v1/chat/completions'
        headers['Authorization'] = f'Bearer {key}'
        payload = {
            'model': model, 'temperature': 0, 'max_completion_tokens': 2048,
            'messages': [{'role': 'system', 'content': prompt}, {'role': 'user', 'content': message}],
            'response_format': {'type': 'json_schema', 'json_schema': {
                'name': 'qualification', 'strict': True, 'schema': schema,
            }},
        }
        if model.startswith('openai/gpt-oss'):
            payload['reasoning_effort'] = 'low'
    return urllib.request.Request(url, json.dumps(payload).encode(), headers)


def parse_completion(provider, data):
    if provider == 'gemini':
        usage = data.get('usageMetadata') or {}
        candidates = data.get('candidates') or [{}]
        candidate = candidates[0]
        finish = candidate.get('finishReason')
        refused = bool(data.get('promptFeedback', {}).get('blockReason')) or finish in (
            'SAFETY', 'RECITATION', 'BLOCKLIST', 'PROHIBITED_CONTENT', 'SPII')
        parts = candidate.get('content', {}).get('parts', [])
        content = ''.join(part.get('text', '') for part in parts if not part.get('thought'))
        counts = (usage.get('promptTokenCount', 0), usage.get('cachedContentTokenCount', 0),
                  usage.get('candidatesTokenCount', 0) + usage.get('thoughtsTokenCount', 0))
        return content, finish == 'STOP', refused, counts, bool(usage)
    usage = data.get('usage') or {}
    choice = (data.get('choices') or [{}])[0]
    message = choice.get('message') or {}
    counts = (usage.get('prompt_tokens', 0),
              (usage.get('prompt_tokens_details') or {}).get('cached_tokens', 0),
              usage.get('completion_tokens', 0))
    return (message.get('content'), choice.get('finish_reason') == 'stop',
            bool(message.get('refusal')) or choice.get('finish_reason') == 'content_filter',
            counts, bool(usage))


def extract(message, variant='v2', mode='offline'):
    if variant not in ('v1', 'v2'):
        raise ValueError('PROMPT_VERSION must be v1 or v2')
    if mode == 'offline':
        return offline(message, variant), {'provider': 'offline-rules', 'prompt': variant,
                                            'attempts': 1, 'usage': {}, 'cost_usd': 0.0}
    if mode != 'live':
        raise ValueError('EXTRACTOR must be offline or live')
    provider, model, key_name = provider_settings()
    key = os.getenv(key_name)
    if not key:
        raise RuntimeError(f'{key_name} missing')
    rates = pricing(provider, model)
    schema = structured_schema()
    prompt = (ROOT / 'prompts' / f'{variant}.txt').read_text(encoding='utf-8')
    usage = dict(input_tokens=0, cached_tokens=0, output_tokens=0)
    complete_usage = True
    repair = False
    last = 'unknown failure'
    for attempt in range(1, 4):
        delay = .5 * 2 ** (attempt - 1)
        instructions = prompt + ('\\nReturn a complete schema-valid response with explicit nulls.' if repair else '')
        try:
            request = provider_request(provider, model, key, instructions, mask(message), schema)
            with urllib.request.urlopen(request, timeout=15) as response:
                data = json.load(response)
            content, finished, refused, counts, measured = parse_completion(provider, data)
            complete_usage = complete_usage and measured
            for k, count in zip(usage, counts):
                usage[k] += count
            if refused:
                last = 'model refusal'
                break
            if not finished:
                raise ValueError('Incomplete response')
            raw = json.loads(content)
            if not isinstance(raw, dict) or raw.keys() != schema['properties'].keys():
                raise ValueError('Missing structured fields')
            result = Qualification.model_validate(raw, strict=True)
            return result, extraction_metrics(provider, model, variant, attempt, usage, rates, complete_usage)
        except urllib.error.HTTPError as error:
            last = f'HTTP {error.code}'
            if error.code == 429:
                retry = error.headers.get('Retry-After', '') if error.headers else ''
                try:
                    delay = max(delay, min(float(retry), 30))
                except ValueError:
                    delay = max(delay, 7)
            error.close()
            if error.code not in (408, 409, 429) and error.code < 500:
                break
        except (ValueError, KeyError, TypeError) as error:
            last = type(error).__name__
            repair = True
        except (TimeoutError, OSError) as error:
            last = type(error).__name__
            complete_usage = False
        if attempt < 3:
            time.sleep(delay)
    metrics = extraction_metrics(provider, model, variant, attempt, usage, rates, complete_usage)
    metrics['provider'] = 'failed'
    raise ExtractionError(f'{provider} extraction failed: {last}', metrics)


def extraction_metrics(provider, model, variant, attempt, usage, rates, complete_usage):
    counts = (usage['input_tokens'] - usage['cached_tokens'],
              usage['cached_tokens'], usage['output_tokens'])
    cost = None
    if complete_usage and all(rate is not None or count == 0 for count, rate in zip(counts, rates)):
        if rates[0] is not None and rates[2] is not None:
            cost = sum(count * (rate or 0) for count, rate in zip(counts, rates)) / 1e6
    return {'provider': provider, 'model': model, 'prompt': variant, 'attempts': attempt,
            'usage': usage, 'cost_usd': cost, 'rates_usd_per_million': dict(zip(RATE_NAMES, rates))}
