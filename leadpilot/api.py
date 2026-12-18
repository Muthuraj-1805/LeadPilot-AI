import json
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError, BaseModel
from .schema import Text
from .extract import provider_settings
from .workflow import CRM, normalize
ROOT=Path(__file__).resolve().parents[1]
crm=CRM(os.getenv('LEADPILOT_DB','leadpilot.sqlite'),os.getenv('EXTRACTOR','offline'),os.getenv('PROMPT_VERSION','v2'))
app=FastAPI(title='LeadPilot AI',version='1.0')
@app.get('/')
def home():return FileResponse(ROOT/'static/index.html')
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/api/health')
def health():return {'status':'ok','extractor':crm.mode,'prompt':crm.variant,'provider':provider_settings()[0] if crm.mode=='live' else None,'delivery':'live' if os.getenv('DELIVERY_WEBHOOK_URL') else 'simulated','calendar':'live' if os.getenv('GOOGLE_ACCESS_TOKEN') else 'simulated'}
@app.post('/api/webhook/{source}')
def webhook(source:str,payload:dict):
    if source not in ('instagram','website'):raise HTTPException(404,'Unknown source')
    try:return crm.ingest(normalize(source,payload))
    except ValidationError as error:
        raise HTTPException(422,error.errors(include_url=False,include_context=False,include_input=False))
    except (KeyError,ValueError):raise HTTPException(422,'Invalid webhook fields')
    except Exception:raise HTTPException(503,'Processing failed; retry same event ID')
@app.get('/api/leads')
def leads(summary:bool=False):return crm.list(summary=summary)
@app.get('/api/leads/{lead_id}')
def lead(lead_id:str):
    try:return crm.get(lead_id)
    except KeyError:raise HTTPException(404,'Lead not found')
class Booking(BaseModel):slot:str
@app.post('/api/leads/{lead_id}/book')
def book(lead_id:str,body:Booking):
    try:return crm.book(lead_id,body.slot)
    except ValueError as e:raise HTTPException(409,str(e))
class Review(BaseModel):owner:Text='Sales';close:bool=False
@app.post('/api/leads/{lead_id}/review')
def review(lead_id:str,body:Review):
    try:return crm.handover(lead_id,body.owner,body.close)
    except ValueError as e:raise HTTPException(409,str(e))
@app.get('/api/errors')
def errors():return crm.errors()
@app.get('/api/evaluation')
def evaluation():
    reports = {}
    for mode, filename in [('offline','results.json'),('live','live_results.json')]:
        path = ROOT / 'evaluation' / filename
        if path.exists():
            reports[mode] = json.loads(path.read_text(encoding='utf-8'))
    return {'reports': reports}

@app.post('/api/maintenance/expire')
def expire():return {'expired':crm.expire()}
