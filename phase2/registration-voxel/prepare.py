"""Provision single-purpose projects with ordinary developer access. Never use an existing unrelated project."""
from pathlib import Path
import os,json,re,time,sys,subprocess as sp,shutil,hashlib,datetime as dt
from concurrent.futures import ThreadPoolExecutor
from create import write,manifest
HERE=Path(__file__).resolve().parent
def getroot():
 if os.environ.get('MB_ROOT'):return Path(os.environ['MB_ROOT']).expanduser().resolve()
 return Path((HERE.parent/'root').read_text().strip())
ROOT=getroot()
CLI=ROOT/'tools/node_modules/.bin/virtualmatter'
PROJECTS={'e':'Evolving World','l':'Lighthouse','v':'Fishing Village'}
def desc(slot):
 assert re.fullmatch('(?:e0[3-5]|[lv]0[1-3])',slot)
 return 'MatterBench · '+PROJECTS[slot[0]]+' '+slot.upper()
def cli(args,cwd,timeout=140):
 return sp.run([str(CLI),*args],cwd=cwd,timeout=timeout,text=True,capture_output=True,errors='replace')
def getlist(name):
 r=cli(['list','--json'],ROOT)
 assert r.returncode==0
 projects=[p for p in json.loads(r.stdout) if p['name']==name]
 assert len(projects)<=1,'Ambiguous project name'
 return projects
def vmsetup(base,name):
 receipt=base/'private'
 remote=receipt/'target.json'
 prepared=receipt/'pulled'
 if not remote.is_file():
  if not (receipt/'making').exists():
   assert not getlist(name),'Project name already exists. Refusing access.'
   (receipt/'making').write_text(str(time.time()))
   a=cli(['make',name,'--region','EU','--track','stable','--no-pull','--json'],base,timeout=240)
   (receipt/'creation.log').write_text(a.stdout+'\n'+a.stderr)
   (receipt/'created').write_text(str(a.returncode))
  found=getlist(name)
  assert len(found)==1,'No unambiguous creation receipt. Inspect manually, never repeat make blindly.'
  t=found[0];assert t['name']==name and t['id'] and t['edit_url'].startswith('https://')
  write(remote,{k:t.get(k) for k in ('id','name','region','framing_id','edit_url','play_url')})
  print('Created new hosted editor',name,flush=True)
 t=json.loads(remote.read_text());assert t['name']==name
 mirror=base/'project'
 if not prepared.exists():
  for i in range(3):
   if mirror.exists():
    assert not (base/'work').exists()
    mirror.rename(receipt/('pull-incomplete-'+str(time.time_ns())))
   num=str(time.time_ns())
   a=cli(['pull',t['edit_url'],'project'],base,timeout=640)
   (receipt/f'pull-{num}.log').write_text(a.stdout+'\n'+a.stderr)
   if a.returncode==0 and (mirror/'.virtualmatter.json').is_file():break
   print('Initial pull did not finish, retaining same editor',i+1,flush=True)
  else:raise RuntimeError('No verified project pull')
  prepared.write_text(str(time.time()))
 if not (receipt/'guest.json').is_file():
  v=cli(['embed','https://make.virtualmatter.ai/projects/'+str(t['id'])],base)
  assert v.returncode==0,'Check guest link in the new project'
  res=json.loads(v.stdout)
  assert str(res['project_id'])==str(t['id']) and res['name']==name and re.fullmatch('https://play[.]virtualmatter[.]ai/p/[A-Za-z0-9_-]+',res['player_url'])
  write(receipt/'guest.json',{'name':name,'status':res['status'],'url':res['player_url']})
 status=cli(['status','--json'],mirror)
 assert status.returncode==0,'Editor status unavailable'
 state=json.loads(status.stdout)
 write(receipt/'initial-status.json',state)
 ver=state['engine']['editor']
 print('Guest link',json.loads((receipt/'guest.json').read_text())['status'],'engine',ver.get('pinned_iteration'),ver.get('running_iteration'),state['server'].get('state'),flush=True)
 if not (receipt/'mirror.sha.json').exists():
  duplicate=manifest(mirror)
  write(receipt/'mirror.sha.json',duplicate)
  # Reuse physical storage only when an ordinary fresh pull yielded the exact same bytes.
  template=ROOT/'starter-cache'
  if sys.platform=='darwin':
   if not template.exists():
    template.mkdir()
    for part in ['Assets','Voxels','Fonts','UI','Editor Tools','FPS Game','Shaders','Combustion','Skills']:
     src=mirror/part
     if src.is_dir():sp.run(['cp','-cR',src,template/part],check=True)
    write(ROOT/'starter-cache.sha.json',manifest(template))
   elif (ROOT/'starter-cache.sha.json').exists():
    hashes=json.loads((ROOT/'starter-cache.sha.json').read_text())
    new=0
    for part,value in duplicate.items():
     dest=mirror/part
     if hashes.get(part)!=value or dest.stat().st_size<12000:continue
     copyclone(template/part,dest)
     new+=1
    print('Shared storage for',new,'identical starter files',flush=True)
   assert manifest(mirror)==duplicate
 work=base/'work'
 if not work.exists():
  clonefolder(mirror,work)
  for item in list(work.iterdir()):
   if item.name.startswith('.') or item.name=='atomo':item.rename(receipt/('mirror-'+item.name))
  assert not any(i.is_symlink() for i in work.rglob('*'))
  for path in work.rglob('*'):
   if path.suffix=='.md' and path.is_file():
    s=path.read_text(errors='replace')
    if str(Path.home()) in s:path.write_text(s.replace(str(Path.home()),'~'))
  (work/'tmp').mkdir(exist_ok=True)
 return {'cli':sp.check_output([str(CLI),'--version'],text=True).strip(),'engine':{k:ver.get(k) for k in ['pinned','running_branch','running_commit','running_iteration']},'region':'EU','status':state['server']['state']}
def copyclone(source,dest):
 assert source.is_file() and not source.is_symlink() and not dest.is_symlink()
 temp=dest.parent/('.mb-clone-'+str(time.time_ns()))
 if sys.platform=='darwin':sp.run(['cp','-c',source,temp],check=True)
 else:shutil.copyfile(source,temp)
 os.replace(temp,dest)
def clonefolder(source,dest):
 assert not dest.exists()
 if sys.platform=='darwin':sp.run(['cp','-cR',source,dest],check=True)
 else:shutil.copytree(source,dest,symlinks=True)
def websetup(base):
 orig=HERE/'starter'
 work=base/'work';work.mkdir(exist_ok=True)
 for f in ('package.json','package-lock.json'):shutil.copyfile(orig/f,work/f)
 (work/'tmp').mkdir(exist_ok=True)
 env={**os.environ,'PATH':'/opt/homebrew/bin:/bin:/usr/bin:/usr/sbin:/sbin'}
 npm=['npm','ci','--ignore-scripts','--no-audit','--no-fund','--registry=https://registry.npmjs.org/']
 r=sp.run(npm,env=env,cwd=work,capture_output=True,text=True,timeout=210)
 (base/'private/install.log').write_text(r.stdout+'\n'+r.stderr)
 assert r.returncode==0
 deps=json.loads((work/'package.json').read_text())['dependencies']
 for k,v in deps.items():assert json.loads((work/'node_modules'/k/'package.json').read_text())['version']==v
 return {k:sp.check_output([k,'--version'],env=env,text=True).strip() for k in ['node','npm']}|{'dependencies':deps}
def prepare(slot,arm):
 name=desc(slot)
 assert arm in ('vm','three')
 base=ROOT/(slot+'-'+arm)
 assert not (base/'telemetry/turn-01').exists(),'A trial already started here'
 rec=base/'private'
 rec.mkdir(parents=True,exist_ok=True)
 for n in ('home','telemetry'):(base/n).mkdir(exist_ok=True)
 out=base/'telemetry/setup.json'
 if out.exists():return json.loads(out.read_text())
 if not (rec/'start').exists():(rec/'start').write_text(str(time.time()))
 start=float((rec/'start').read_text())
 data=vmsetup(base,name) if arm=='vm' else websetup(base)
 startfiles=manifest(base/'work')
 write(rec/'input-files.json',startfiles)
 row={'slot':slot,'kind':arm,'setup_started':start,'setup_seconds':round(time.time()-start,3),'starter_sha256':hashlib.sha256(json.dumps(startfiles,sort_keys=True).encode()).hexdigest(),'starter_files':len(startfiles),**data}
 write(out,row)
 print(slot,arm,len(startfiles),'files',row['setup_seconds'],'s',flush=True)
 return row
if __name__=='__main__':
 os.umask(0o077)
 with ThreadPoolExecutor(2) as pool:
  for t in [pool.submit(prepare,sys.argv[1],k) for k in ['vm','three']]:t.result()
