import json, os, re, sqlite3, time, uuid, hashlib, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
from .schema import Event, InstagramWebhook, Qualification, WebsiteWebhook
from .extract import ExtractionError, extract, mask
def now(): return datetime.now(timezone.utc).isoformat()
def dump(x): return json.dumps(x,ensure_ascii=False)
def parse(x): return json.loads(x)
TRANSITIONS={'New':{'Qualifying','Opted-out'},'Qualifying':{'Scored','Opted-out'},'Scored':{'Qualifying','Follow-up Sent','Handed Over','Parked','Opted-out'},'Follow-up Sent':{'Qualifying','Booked','Handed Over','Opted-out'},'Booked':{'Closed','Handed Over','Opted-out'},'Parked':{'Qualifying','Opted-out'},'Handed Over':{'Qualifying','Closed','Opted-out'},'Closed':{'Opted-out'},'Opted-out':set()}
INJECT = (r'ignore\b.{0,45}\b(?:rules|instructions|prompt)|system\s+prompt|'
          r'(?:mark|classify|label|score|route)\s+me(?:\s+as)?\s+hot|override\s+(?:score|policy|rules)|'
          r'</?(?:system|assistant|developer)>|["\x27](?:score|route|confidence|owner)["\x27]\s*:')
SENSITIVE = (r'complaint|legal action|sue you|lawyer|attorney|human please|real person|'
             r'(?:speak|talk|connect|transfer).{0,45}\b(?:human|agent|representative)\b|'
             r'\b(?:abusive|idiot|moron|fraud|fuck\w*)\b')
OPTOUT = (r'\b(?:unsubscribe|opt[ -]?out|stop (?:all )?(?:messages|messaging|contacting|sending)|'
          r'do not (?:contact|message|text|email|call)|don.t (?:contact|message|text|email|call)|remove me)\b'
          r'|^stop[.!\s]*$')
EMAIL = r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}'
PHONE = r'\+?\d[\d ().-]{6,}\d'
HANDLE = r'[A-Za-z0-9_.]{1,30}'


def normalize(source, payload):
    if source == 'instagram':
        body = InstagramWebhook.model_validate(payload)
        contact = body.sender.model_dump(exclude={'username'})
        contact['handle'] = body.sender.username or body.sender.handle
        return Event(event_id=body.event_id, source=source, contact=contact,
                     message=body.message if isinstance(body.message, str) else body.message.text)
    if source != 'website':
        raise ValueError('Unknown source')
    body = WebsiteWebhook.model_validate(payload)
    return Event(event_id=body.submission_id, source=source, message=body.message,
                 contact=body.model_dump(exclude={'submission_id', 'message'}))


def identify(contact, message=''):
    # Free-text contact is a fallback when the structured payload omits a field.
    data = contact.model_dump(exclude_none=True)
    for kind, pattern in {'email': EMAIL, 'phone': PHONE, 'handle': '@' + HANDLE,
                          'name': r'[^\r\n;,.!?]{1,80}'}.items():
        match = re.search(rf'\b{kind}\s*:\s*({pattern})', message, re.I)
        if match and not data.get(kind, '').strip():
            data[kind] = match[1]
    normalized = {}
    for kind, value in data.items():
        value = value.strip()
        if kind == 'email':
            value = value.lower() if re.fullmatch(EMAIL, value) else ''
        elif kind == 'phone':
            digits = re.sub(r'\D', '', value)
            value = ('+' if value.startswith('+') else '') + digits if 8 <= len(digits) <= 15 else ''
            # Preserve Indian local and +91 matching without truncating other prefixes.
            if len(digits) == 12 and digits.startswith('91'):
                value = digits[2:]
        elif kind == 'handle':
            value = value.lower().lstrip('@')
            if not re.fullmatch(HANDLE, value):
                value = ''
        if value:
            normalized[kind] = value[:180]
    return normalized


def redact_message(message):
    text = re.sub(r'\b(phone)\s*:\s*' + PHONE, r'\1: [phone]', message, flags=re.I)
    return re.sub(r'\b(name|handle)\s*:\s*[^\r\n;,.!?]+',
                  lambda match: match[1] + ': [redacted]', mask(text), flags=re.I)


def score(q):
    signals={'defined need':35 if q.need and q.intent=='business' else 0,'budget mentioned':25 if q.budget else 0,'urgent timeline':25 if q.timeline and re.search(r'asap|urgent|today|tomorrow|this week|within [1-7] days',q.timeline,re.I) else 10 if q.timeline else 0,'decision maker':15 if q.decision_maker else 0}
    total=sum(signals.values()) if q.intent=='business' else 0
    if q.intent!='business': signals={k:0 for k in signals}
    label='Hot' if total>=75 else 'Warm' if total>=35 else 'Cold'
    return label,total,signals
class CRM:
    def __init__(self,path,mode='offline',variant='v2'):
        if mode not in ('offline', 'live') or variant not in ('v1', 'v2'):
            raise ValueError('Invalid extractor mode or prompt version')
        self.path=os.fspath(path); self.mode=mode; self.variant=variant
        with self.db() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS leads(id TEXT PRIMARY KEY, source TEXT, contact TEXT, qualification TEXT, score TEXT, points INTEGER, reason TEXT, confidence REAL, status TEXT, owner TEXT, created_at TEXT, updated_at TEXT, route TEXT, messages INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS identities(kind TEXT,value TEXT,lead_id TEXT REFERENCES leads(id),PRIMARY KEY(kind,value));
            CREATE TABLE IF NOT EXISTS events(event_key TEXT PRIMARY KEY,lead_id TEXT REFERENCES leads(id));
            CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY,lead_id TEXT,at TEXT,kind TEXT,details TEXT);
            CREATE TABLE IF NOT EXISTS outbox(action_id TEXT PRIMARY KEY,lead_id TEXT,kind TEXT,body TEXT,state TEXT,attempts INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY,lead_id TEXT,at TEXT,stage TEXT,error TEXT,payload TEXT,resolved INTEGER DEFAULT 0);
            """)
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=5); c.row_factory=sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        try: yield c; c.commit()
        except: c.rollback(); raise
        finally: c.close()
    def audit(self,c,l,kind,details): c.execute('INSERT INTO activity(lead_id,at,kind,details) VALUES(?,?,?,?)',(l,now(),kind,dump(details)))
    def error(self,c,l,stage,error,payload=None): c.execute('INSERT INTO errors(lead_id,at,stage,error,payload) VALUES(?,?,?,?,?)',(l,now(),stage,mask(error),dump(payload) if payload else None))
    def transition(self,c,l,new):
        old=c.execute('SELECT status FROM leads WHERE id=?',(l,)).fetchone()[0]
        if new==old:return
        if new not in TRANSITIONS[old]:raise ValueError(f'Invalid status transition: {old} → {new}')
        c.execute('UPDATE leads SET status=?,updated_at=? WHERE id=?',(new,now(),l))
        self.audit(c,l,'transition',{'from':old,'to':new})
    def action(self,c,l,event,kind,body):
        r=c.execute('SELECT status,messages FROM leads WHERE id=?',(l,)).fetchone()
        if r['status']=='Opted-out' or r['messages']>=3:return False
        aid=hashlib.sha256(f'{event}:{kind}'.encode()).hexdigest()
        if c.execute('SELECT 1 FROM outbox WHERE action_id=? OR (lead_id=? AND kind=? AND body=?)',
                     (aid,l,kind,body)).fetchone():
            return False
        c.execute('INSERT INTO outbox VALUES(?,?,?,?,?,0)',(aid,l,kind,body,'pending'))
        c.execute('UPDATE leads SET messages=messages+1 WHERE id=?',(l,))
        self.audit(c,l,'action_queued',{'kind':kind,'body':body,'action_id':aid})
        return True
    def ingest(self,event):
        for i in range(3):
            try:
                result=self._ingest(event); self.deliver(result['id']); return self.get(result['id'])|{'duplicate_event':result['duplicate_event'],'duplicate_identity':result['duplicate_identity'],'metrics':result.get('metrics',{})}
            except sqlite3.OperationalError:
                if i<2:time.sleep(.15*(i+1))
                else:
                    # Separate dead-letter file survives a locked/unavailable database.
                    with open(self.path+'.deadletter.jsonl','a') as f:f.write(dump({'at':now(),'stage':'crm','event_id':event.event_id,'source':event.source,'error':'database unavailable'})+'\n')
                    raise
    def _ingest(self,e):
        key=e.source+':'+e.event_id
        message=e.message
        contact=identify(e.contact, message)
        message_hash=hashlib.sha256(message.encode()).hexdigest()
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            old=c.execute('SELECT lead_id FROM events WHERE event_key=?',(key,)).fetchone()
            if old:return {'id':old[0],'duplicate_event':True,'duplicate_identity':True}
            matches=set()
            for k,v in contact.items():
                if k!='name' and v:
                    a=c.execute('SELECT lead_id FROM identities WHERE kind=? AND value=?',(k,v)).fetchone()
                    if a:matches.add(a[0])
            conflict=len(matches)>1
            dup=len(matches)==1
            l=next(iter(matches)) if dup else uuid.uuid4().hex
            if not dup:
                c.execute('INSERT INTO leads VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(l,e.source,dump(contact),dump({}),'Cold',0,'Not scored',0,'New','AI',now(),now(),'pending',0))
            row=c.execute('SELECT * FROM leads WHERE id=?',(l,)).fetchone()
            combined=parse(row['contact'])|contact if not conflict else {}
            c.execute('UPDATE leads SET contact=?,updated_at=? WHERE id=?',(dump(combined),now(),l))
            for k,v in contact.items():
                if k!='name' and v and not conflict:c.execute('INSERT OR IGNORE INTO identities VALUES(?,?,?)',(k,v,l))
            c.execute('INSERT INTO events VALUES(?,?)',(key,l)); self.audit(c,l,'input',{'source':e.source,'event_id':e.event_id,'message':redact_message(message),'message_hash':message_hash,'contact_fields':list(contact),'identity_match':dup})
            if row['status']=='Opted-out' or re.search(OPTOUT,message,re.I):
                for lead_id in matches | {l}:
                    self.transition(c,lead_id,'Opted-out')
                    c.execute("UPDATE leads SET route='opt_out',owner='None' WHERE id=?",(lead_id,))
                    c.execute("UPDATE outbox SET state='cancelled' WHERE lead_id=? AND state IN ('pending','failed')",(lead_id,))
                    self.audit(c,lead_id,'decision',{'route':'opt_out','reason':'Consent revoked'})
                return {'id':l,'duplicate_event':False,'duplicate_identity':dup}
            risky=bool(re.search(SENSITIVE,message,re.I))
            injection=bool(re.search(INJECT,message,re.I))
            if row['status']=='Booked' and (risky or injection):
                self.transition(c,l,'Handed Over')
                c.execute("UPDATE leads SET route='human_review',owner='Sales',reason='Booked lead requested safety review' WHERE id=?",(l,))
                self.audit(c,l,'decision',{'route':'human_review','reason':'Safety review after booking'})
                return {'id':l,'duplicate_event':False,'duplicate_identity':dup}
            if row['status'] in ('Booked','Closed','Handed Over'):
                self.audit(c,l,'decision',{'route':row['route'],'reason':'Existing human-owned or terminal record retained'});return {'id':l,'duplicate_event':False,'duplicate_identity':dup}
            same=c.execute("SELECT details FROM activity WHERE lead_id=? AND kind='input' ORDER BY id DESC LIMIT 1 OFFSET 1",(l,)).fetchone()
            previous=parse(same[0]) if same else {}
            same_message=(previous.get('message_hash')==message_hash if 'message_hash' in previous
                          else previous.get('message')==redact_message(message))
            if dup and same_message:
                self.audit(c,l,'decision',{'route':row['route'],'reason':'Identical cross-channel enquiry; no extra outreach'})
                return {'id':l,'duplicate_event':False,'duplicate_identity':True}
            self.transition(c,l,'Qualifying')
            metrics={}; failure=False
            if risky or injection or conflict:
                q=Qualification(confidence=0.0); metrics={'provider':'guardrail','prompt':self.variant,'cost_usd':0.0}
            else:
                try:q,metrics=extract(redact_message(message),self.variant,self.mode)
                except Exception as ex:
                    self.error(c,l,'llm',str(ex) if isinstance(ex, ExtractionError) else type(ex).__name__)
                    q=Qualification(confidence=0.0)
                    failure=True
                    metrics=getattr(ex,'metrics',{'provider':'failed','prompt':self.variant,'cost_usd':None})
                prior=parse(row['qualification'])
                if prior and not failure and row['route'] in ('clarify','warm_followup','hot_booking'):
                    data=q.model_dump()
                    for k in ('need','budget','timeline','decision_maker','company','location'):
                        if data[k] is None:data[k]=prior.get(k)
                    new_signal=any(getattr(q,k) is not None for k in ('budget','timeline','decision_maker','company','location'))
                    if q.intent=='unknown' and data['need'] and new_signal:
                        data['intent']='business'
                        data['confidence']=max(q.confidence,min(prior.get('confidence',.65),.85))
                    q=Qualification.model_validate(data)
            label,points,signals=score(q)
            reason=', '.join(f'{k}: +{v}' for k,v in signals.items() if v) or 'No verified buying signals'
            self.audit(c,l,'model_output',{'qualification':{k:mask(v) if isinstance(v,str) else v for k,v in q.model_dump().items()},**metrics})
            self.transition(c,l,'Scored')
            reachable=any(combined.get(k) for k in ('email','phone','handle'))
            missing=[k for k in ('need','budget','timeline') if not getattr(q,k)]
            review_reason = ('potential prompt manipulation' if injection else 'sensitive enquiry' if risky
                             else 'conflicting identities' if conflict else 'extraction failed' if failure
                             else 'missing reachable contact' if not reachable else None)
            if review_reason:route='human_review'; status='Handed Over'; owner='Sales'; reason+='; '+review_reason
            elif q.confidence<.65:route='human_review';status='Handed Over';owner='Sales';reason+='; low confidence'
            elif label=='Hot':route='hot_booking';status='Follow-up Sent';owner='AI';self.action(c,l,key,'booking_invite','Thanks for your interest! Would you like a consultation on Google Meet? Reply with your preferred date, time and time zone. A slot is not confirmed yet.')
            elif label=='Warm' and missing and row['route']!='clarify':
                route='clarify';status='Follow-up Sent';owner='AI'; questions={'need':'What service do you need?','budget':'What budget range are you considering?','timeline':'When would you like to start?'}
                self.action(c,l,key,'clarification','Thanks for your interest in '+(q.need if q.need in ('website','mobile app','AI automation','cloud','software') else 'our services')+'! '+' '.join(questions[k] for k in missing[:2]))
            elif label=='Warm':route='warm_followup';status='Follow-up Sent';owner='AI';self.action(c,l,key,'followup','Thanks for your interest in our '+(q.need if q.need in ('website','mobile app','AI automation','cloud','software') else 'technology')+' services. We can discuss your requirements when you are ready. Would you like to share more project details?')
            else:route='park';status='Parked';owner='AI'
            if status=='Follow-up Sent' and row['messages']>=3:route='human_review';status='Handed Over';owner='Sales';reason+='; outreach limit reached'
            if route=='human_review':
                c.execute("UPDATE outbox SET state='cancelled' WHERE lead_id=? AND state='pending'",(l,))
            c.execute('UPDATE leads SET qualification=?,score=?,points=?,reason=?,confidence=?,route=?,owner=?,updated_at=? WHERE id=?',(dump(q.model_dump()),label,points,reason,q.confidence,route,owner,now(),l))
            self.transition(c,l,status);self.audit(c,l,'decision',{'score':label,'points':points,'signals':signals,'route':route,'reason':reason})
            return {'id':l,'duplicate_event':False,'duplicate_identity':dup,'metrics':metrics}
    def deliver(self,l):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            rows=c.execute("SELECT * FROM outbox WHERE lead_id=? AND state IN ('pending','failed') AND attempts<3",(l,)).fetchall()
            for r in rows:
                status=c.execute('SELECT status FROM leads WHERE id=?',(l,)).fetchone()[0]
                if status!='Follow-up Sent':c.execute("UPDATE outbox SET state='cancelled' WHERE action_id=?",(r['action_id'],));continue
                for i in range(r['attempts'],3):
                    c.execute('UPDATE outbox SET attempts=attempts+1 WHERE action_id=?',(r['action_id'],))
                    try:
                        url=os.getenv('DELIVERY_WEBHOOK_URL')
                        if url:
                            req=urllib.request.Request(url,dump({'lead_id':l,'body':r['body'],'action_id':r['action_id']}).encode(),{'Content-Type':'application/json','Idempotency-Key':r['action_id']})
                            with urllib.request.urlopen(req,timeout=5):pass
                        c.execute("UPDATE outbox SET state=? WHERE action_id=?",('sent' if url else 'simulated',r['action_id']))
                        self.audit(c,l,'delivery',{'mode':'webhook' if url else 'simulated','action_id':r['action_id'],'kind':r['kind']});break
                    except (OSError, ValueError):
                        c.execute("UPDATE outbox SET state='failed' WHERE action_id=?",(r['action_id'],))
                        if i==2:
                            self.error(c,l,'delivery','Delivery failed after 3 attempts',{'action_id':r['action_id']})
                            current=c.execute('SELECT status FROM leads WHERE id=?',(l,)).fetchone()[0]
                            if current=='Follow-up Sent':
                                self.transition(c,l,'Handed Over')
                                c.execute("UPDATE leads SET owner='Sales',route='human_review' WHERE id=?",(l,))
                        else:
                            time.sleep(.2 * 2 ** i)
    def book(self,l,slot):
        start=datetime.fromisoformat(slot.replace('Z','+00:00'))
        if start.tzinfo is None or start<=datetime.now(timezone.utc):raise ValueError('Select a future time with timezone')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM leads WHERE id=?',(l,)).fetchone()
            if not r or r['status']!='Follow-up Sent' or r['route']!='hot_booking':raise ValueError('No eligible booking invitation')
            token=os.getenv('GOOGLE_ACCESS_TOKEN'); result={'slot':start.isoformat(),'mode':'simulated','state':'requested','provider':'Google Meet','note':'Demo only; no real event or availability confirmed'}
            if token:
                from urllib.parse import quote
                cal=quote(os.getenv('GOOGLE_CALENDAR_ID','primary'),safe='')
                eventid=hashlib.sha256(l.encode()).hexdigest()[:32]
                base=f'https://www.googleapis.com/calendar/v3/calendars/{cal}/events'
                event={'id':eventid,'summary':'LeadPilot consultation request','start':{'dateTime':start.isoformat()},'end':{'dateTime':(start+timedelta(minutes=30)).isoformat()},'conferenceData':{'createRequest':{'requestId':eventid,'conferenceSolutionKey':{'type':'hangoutsMeet'}}}}
                email=parse(r['contact']).get('email')
                if email:event['attendees']=[{'email':email}]
                headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
                try:
                    with urllib.request.urlopen(urllib.request.Request(base+'?conferenceDataVersion=1&sendUpdates=all',dump(event).encode(),headers),timeout=12) as f: g=json.load(f)
                except urllib.error.HTTPError as ex:
                    ex.close()
                    if ex.code!=409:
                        self.error(c,l,'booking','Calendar request failed')
                        return {'state':'failed','mode':'live'}
                    try:
                        with urllib.request.urlopen(urllib.request.Request(base+'/'+eventid,headers=headers),timeout=12) as f:
                            g=json.load(f)
                    except (OSError, ValueError):
                        self.error(c,l,'booking','Calendar recovery lookup failed')
                        return {'state':'failed','mode':'live'}
                except (OSError, ValueError):
                    self.error(c,l,'booking','Calendar connection failed')
                    return {'state':'failed','mode':'live'}
                if not isinstance(g,dict) or g.get('id')!=eventid:
                    self.error(c,l,'booking','Unexpected calendar response')
                    return {'state':'failed','mode':'live'}
                result={'slot':g.get('start',{}).get('dateTime',start.isoformat()),'mode':'live','state':'calendar_created','event_id':g['id'],'meet_url':g.get('hangoutLink'),'note':'Conference may be pending; organizer must verify availability.'}
            self.transition(c,l,'Booked'); self.audit(c,l,'booking',result);return result
    def get(self,l):
        with self.db() as c:
            r=c.execute('SELECT * FROM leads WHERE id=?',(l,)).fetchone()
            if not r:raise KeyError(l)
            d=dict(r)
            for k in ('contact','qualification'):d[k]=parse(d[k])
            d['activity']=[dict(x)|{'details':parse(x['details'])} for x in c.execute('SELECT * FROM activity WHERE lead_id=? ORDER BY id',(l,))]
            d['outbox']=[dict(x) for x in c.execute('SELECT * FROM outbox WHERE lead_id=?',(l,))]
            return d
    def list(self, summary=False):
        with self.db() as c:
            if summary:
                return [dict(row) | {'contact': parse(row['contact'])}
                        for row in c.execute('SELECT id,source,contact,score,points,confidence,status,owner,route '
                                             'FROM leads ORDER BY updated_at DESC')]
            ids = [row[0] for row in c.execute('SELECT id FROM leads ORDER BY updated_at DESC')]
        return [self.get(lead_id) for lead_id in ids]
    def handover(self,l,owner,close=False):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            r=c.execute('SELECT status FROM leads WHERE id=?',(l,)).fetchone()
            if not r or r[0]!='Handed Over':raise ValueError('Lead is not awaiting handover')
            c.execute('UPDATE leads SET owner=?,updated_at=? WHERE id=?',(owner,now(),l))
            if close:self.transition(c,l,'Closed')
            self.audit(c,l,'human_feedback',{'owner':owner,'outcome':'closed' if close else 'accepted'})
        return self.get(l)
    def expire(self, hours=48):
        """Escalate unanswered warm leads after the documented SLA."""
        cutoff=(datetime.now(timezone.utc)-timedelta(hours=hours)).isoformat()
        expired=[]
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            rows=c.execute("SELECT id FROM leads WHERE route='clarify' AND status='Follow-up Sent' AND updated_at<=?",(cutoff,)).fetchall()
            for r in rows:
                l=r['id']
                self.transition(c,l,'Handed Over')
                c.execute("UPDATE leads SET confidence=MIN(confidence,0.6),route='human_review',owner='Sales',reason=reason||'; no clarification reply within SLA' WHERE id=?",(l,))
                self.audit(c,l,'decision',{'route':'human_review','reason':'Clarification expired; retain conservative score'})
                expired.append(l)
        return expired
    def errors(self):
        with self.db() as c:return [dict(r) for r in c.execute('SELECT * FROM errors ORDER BY id DESC')]
