import json
import os
import time
import re
import math
import urllib.request
import urllib.error
from .paper_loader import ROOT

def load_env():
    path=ROOT/'.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line=line.strip()
            if not line or line.startswith('#') or '=' not in line: continue
            k,v=line.split('=',1); os.environ.setdefault(k.strip(),v.strip().strip('"\''))

class LLMClient:
    def __init__(self):
        load_env()
        self.base=os.getenv('LLM_BASE_URL','https://openrouter.ai/api/v1').rstrip('/')
        self.key=os.getenv('LLM_API_KEY','')
        self.model=os.getenv('LLM_MODEL','').strip()
        if not self.model: raise ValueError('Set LLM_MODEL in .env')
        if not self.key and not self.base.startswith(('http://localhost:','http://127.0.0.1:')): raise ValueError('Set LLM_API_KEY in .env')
        self.temperature=float(os.getenv('LLM_TEMPERATURE','0'))
        self.max_tokens=int(os.getenv('LLM_MAX_OUTPUT_TOKENS','1200'))
        self.timeout=float(os.getenv('LLM_TIMEOUT','180'))
        self.json_mode=os.getenv('LLM_JSON_MODE','0')=='1'
        self.calls=[]
        self.min_interval=float(os.getenv("LLM_MIN_INTERVAL", "5" if "generativelanguage.googleapis.com" in self.base else "0"))
        self.max_retries=int(os.getenv("LLM_MAX_RETRIES", "4"))
        self.last_request=None
        if self.min_interval < 0 or self.max_retries < 0: raise ValueError("Invalid retry configuration")
    def _request(self, req, entry):
        attempts=entry.setdefault('attempts', [])
        for attempt in range(self.max_retries+1):
            if self.last_request is not None:
                time.sleep(max(0, self.min_interval-(time.monotonic()-self.last_request)))
            self.last_request=time.monotonic()
            try:
                with urllib.request.urlopen(req,timeout=self.timeout) as response:
                    result=json.load(response)
                attempts.append({'attempt':attempt+1,'status':'ok'})
                return result
            except urllib.error.HTTPError as e:
                body=e.read().decode(errors='replace')
                info={'attempt':attempt+1,'status':e.code}
                attempts.append(info)
                if e.code not in (429, 500, 502, 503, 504) or attempt==self.max_retries:
                    raise RuntimeError(f'LLM API HTTP {e.code}: {body[:1000]}') from e
                # Free-tier daily / zero quota is not a transient RPM limit.
                if e.code==429 and re.search(r'limit:\s*0\b|per day limit|requests_per_day|daily quota',body,re.I):
                    raise RuntimeError(f'LLM API HTTP 429: {body[:1000]}') from e
                delays=[min(60, 10*2**attempt)]
                hint=re.search(r'retry in\s+([0-9.]+)s',body,re.I)
                if hint: delays.append(float(hint.group(1)))
                for hint in re.findall(r'"retryDelay"\s*:\s*"([0-9.]+)s"',body): delays.append(float(hint))
                try: delays.append(float(e.headers.get('Retry-After','0')))
                except (ValueError,TypeError,AttributeError): pass
                delay=math.ceil(max(delays))+2
                info['retry_seconds']=delay
                print(f'[{entry["stage"]}] HTTP {e.code}; retry {attempt+1}/{self.max_retries} in {delay}s',flush=True)
                time.sleep(delay)
    def complete(self, system, prompt, stage):
        payload={'model':self.model,'messages':[{'role':'system','content':system},{'role':'user','content':prompt}], 'temperature':self.temperature,'max_tokens':self.max_tokens}
        if self.json_mode: payload['response_format']={'type':'json_object'}
        headers={'Content-Type':'application/json'}
        if self.key: headers['Authorization']='Bearer '+self.key
        req=urllib.request.Request(self.base+'/chat/completions',data=json.dumps(payload).encode(),headers=headers,method='POST')
        entry={'stage':stage,'model':self.model,'temperature':self.temperature,'max_tokens':self.max_tokens,'messages':payload['messages']}
        self.calls.append(entry); start=time.monotonic()
        try:
            result=self._request(req,entry)
            choice=result['choices'][0]; raw=choice['message']['content']
            entry.update(raw=raw,usage=result.get('usage'),reported_model=result.get('model'),finish_reason=choice.get('finish_reason'),cost=(result.get('usage') or {}).get('cost'))
            if choice.get('finish_reason')=='length': raise ValueError('Truncated model response')
            if not isinstance(raw,str): raise ValueError('Missing text response')
            raw=raw.strip()
            if raw.startswith('```') and raw.endswith('```'):
                raw=raw.split('\n',1)[1].rsplit('```',1)[0].strip()
            obj=json.loads(raw)
            if not isinstance(obj,dict): raise ValueError('Expected JSON object')
            return obj
        except Exception as e:
            entry['error']=str(e); raise
        finally:
            entry['seconds']=round(time.monotonic()-start,3)
