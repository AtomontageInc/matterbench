"""Launch exactly one matched request. Preserve both agents and all partial results."""
from pathlib import Path
import os,json,time,sys,hashlib,subprocess as sp,threading,shutil
from concurrent.futures import ThreadPoolExecutor
from prepare import ROOT,CLI,HERE,prepare,cli,clonefolder,desc,write
from create import launch,manifest,clock
from brief import request
from actions import summarize
def digest(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify_condition():
 index=json.loads((HERE/'protocol.json').read_text())
 for k,h in index['checksums'].items():
  assert digest(HERE/k)==h,k+' changed since protocol freeze'
 assert sp.check_output(['codex','--version'],text=True).strip()==index['agent']['cli']
 assert sp.check_output([str(CLI),'--version'],text=True).strip()==index['platform']['vm']['cli']
 return index
def pair(slot,n):
 plan=verify_condition()
 task={'e':'evolving','v':'village','l':'lighthouse'}[slot[0]]
 assert slot in plan['pairs'] and 1<=n<=len(plan['tasks'][task]['requests'])
 name=desc(slot)
 prompt=request(task,n)
 assert plan['tasks'][task]['requests'][n-1]['brief_sha256']==hashlib.sha256(prompt.encode()).hexdigest()
 limit=plan['minutes']['initial' if n==1 else 'change']
 entries={}
 for kind in ['vm','three']:
  base=ROOT/(slot+'-'+kind)
  data=base/'telemetry'
  assert not (data/f'turn-{n:02d}').exists(),'Slot has an existing attempt'
  if n==1:
   setup=prepare(slot,kind)
   before=json.loads((base/'private/input-files.json').read_text())
   if not (base/'starter').exists():clonefolder(base/'work',base/'starter')
   thread=None
  else:
   prev=data/f'turn-{n-1:02d}'
   res=json.loads((prev/'result.json').read_text())
   thread=res['thread'];assert thread
   before=json.loads((prev/'after.json').read_text())
   assert (prev/'review.json').exists(),'Complete the independent snapshot review before releasing another request'
  assert manifest(base/'work')==before,'Creator workspace changed outside its session'
  entries[kind]=(base,thread)
 vmroot=entries['vm'][0]
 status=cli(['status','--json'],vmroot/'project')
 assert status.returncode==0
 engine=json.loads(status.stdout)['engine']['editor']
 expected=plan['platform']['vm']
 assert engine['pinned']==expected['branch']
 if engine.get('live'):assert engine['running_commit']==expected['commit'],'Runtime changed. Record a separate condition.'
 print(slot,'request',n,clock(time.time()),'condition',digest(HERE/'protocol.json'),flush=True)
 start=threading.Barrier(2)
 def create(kind):
  base,thread=entries[kind];public=base/'telemetry'/f'turn-{n:02d}'
  start.wait()
  result=launch(base,kind,task,n,prompt,limit,keep=task=='evolving',thread=thread)
  write(public/'condition.json',{'slot':slot,'kind':kind,'protocol_sha256':digest(HERE/'protocol.json'),'context_continues':bool(n==1 or result['thread']==thread),'request_sha256':result['user_sha256']})
  summarize(base,n,public/'metrics')
  if thread and result['thread']!=thread:print('CONTEXT DISCONTINUITY',slot,kind,n,flush=True)
  return result
 with ThreadPoolExecutor(2) as pool:
  runs=[pool.submit(create,k) for k in ['vm','three']]
  result=[r.result() for r in runs]
 assert len({r['thread'] for r in result})==2
 assert len({r['user_sha256'] for r in result})==1
 print('Paired sessions ended. Start gap',round(abs(result[0]['start']-result[1]['start']),3),'s',flush=True)
if __name__=='__main__':
 os.umask(0o077)
 pair(sys.argv[1],int(sys.argv[2]))
