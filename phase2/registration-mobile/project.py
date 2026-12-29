"""Local MCP transport, scoped to one creator project. No grader code or deployment credentials."""
import base64, json, mimetypes, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path
from urllib.parse import unquote,urlparse
from hashlib import sha256

HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
WORK=BASE/'work'
SYNC=BASE/'project'
LOG=BASE/'telemetry'
KIND=sys.argv[2]
assert KIND in ('three','vm') and WORK.is_dir() and LOG.is_dir()
CLI=BASE.parent/'tools/node_modules/.bin/virtualmatter'
RUNTIME=LOG/'runtime.json'
MAXFILE=128*1024*1024
def emit(path,obj):
    with path.open('a') as f:f.write(json.dumps(obj,ensure_ascii=False)+'\n')
def sha(b):return sha256(b).hexdigest()
def timing():
    now=time.time()
    cfg=json.loads(RUNTIME.read_text())
    return {'turn':cfg['turn'],'elapsed_s':round(now-cfg['start'],2),'remaining_s':max(0,int(cfg['until']-now))}
def text(s):
    if not isinstance(s,str):s=json.dumps(s,ensure_ascii=False)
    return {'type':'text','text':s}
def clean(s):
    s=s.replace(str(BASE.parent),'<root>').replace(str(Path.home()),'<home>')
    s=re.sub(r'https?://[^\s"]*(?:virtualmatter\.ai|atomontage\.com)[^\s"]*','<world>',s)
    s=re.sub(r'\b(?:[Bb]earer |[Aa]uthorization:|[?&](?:access_token|token|key)=)\S+','[redacted]',s)
    return s
def path(root,name,write=False):
    if not isinstance(name,str) or not name.strip() or name.startswith(('/', '-', '~')) or '\\' in name or any(ord(c)<32 for c in name):raise ValueError('Use a regular project-relative path')
    n=Path(name)
    if not n.parts or any(part.startswith('.') or part.startswith('-') for part in n.parts):raise ValueError('Hidden or parent paths are unavailable')
    cursor=root
    for part in n.parts:
        cursor=cursor/part
        if cursor.is_symlink():raise ValueError('Symlink outside the project boundary')
    if not cursor.resolve().is_relative_to(root.resolve()):raise ValueError('Path leaves project')
    if not write and (not cursor.is_file() or cursor.stat().st_nlink!=1):raise ValueError(f'No eligible file at {name}')
    return cursor
def picture(blob):
    if blob.startswith(b'\xff\xd8'):mime,ext='image/jpeg','.jpg'
    elif blob.startswith(b'\x89PNG'):mime,ext='image/png','.png'
    else: raise ValueError('Screenshot command did not return an image')
    stamp=f'{time.time_ns()}-{sha(blob)[:12]}{ext}'
    (LOG/stamp).write_bytes(blob)
    return [text({'capture':stamp,'bytes':len(blob)}),{'type':'image','data':base64.b64encode(blob).decode(),'mimeType':mime}]
def invoke(args,timeout=85):
    env={k:os.environ[k] for k in ('HOME','PATH','USER','LANG','TMPDIR') if k in os.environ}
    r=sp.run([str(CLI),*args],cwd=SYNC,text=True,errors='replace',env=env,capture_output=True,timeout=timeout)
    msg=clean((r.stdout+'\n'+r.stderr).strip())
    if len(msg)>14000:msg=msg[:3000]+'\n[clipped]\n'+msg[-11000:]
    return {'exit':r.returncode,'output':msg}
def vm(name,a):
    if name in ('push','fetch'):
        files=a.get('paths',[])
        if not (1<=len(files)<=36):raise ValueError('Name 1 to 36 individual files')
        entries=[]
        for f in files:
            if f in ('AGENTS.md','CLAUDE.md','atomo') or f.split('/')[0] in ('tmp','node_modules'):raise ValueError('Specify project content only')
            src=path(WORK,f,write=name=='fetch')
            des=path(SYNC,f,write=True)
            if name=='push':
                des.parent.mkdir(exist_ok=True,parents=True)
                if src.stat().st_size>MAXFILE:raise ValueError('Push only individual files below 128 MiB')
                payload=src.read_bytes()
                if len(payload)>MAXFILE:raise ValueError('File exceeds size limit')
                des.write_bytes(payload)
                h=sha(payload)
                (LOG/'writes').mkdir(exist_ok=True)
                store=LOG/'writes'/h
                if not store.exists():store.write_bytes(payload)
                entries.append({'file':f,'sha256':h,'bytes':len(payload)})
        out=invoke([name,*files],timeout=115)
        if name=='fetch' and out['exit']==0:
            for f in files:
                src=path(SYNC,f);des=path(WORK,f,True)
                if des.exists():raise ValueError('Fetch only writes to a new path in your workspace; use read_synced for an existing file')
                des.parent.mkdir(exist_ok=True,parents=True)
                if sys.platform=='darwin':sp.run(['cp','-c',src,des],check=True)
                else:shutil.copyfile(src,des)
                with des.open('rb') as fsrc:
                    import hashlib
                    entries.append({'file':f,'bytes':des.stat().st_size,'sha256':hashlib.file_digest(fsrc,'sha256').hexdigest()})
        return [text({'files':entries,**out})]
    if name=='read_synced':
        with path(SYNC,a['path']).open('r') as src:return [text(clean(src.read(40000)))]
    if name=='run_lua':
        args=['run-lua','--code',a['code'],'--target',a.get('target','server')]
        if a.get('client'):args+=['--client',str(a['client'])]
        return [text(invoke(args))]
    if name=='errors':
        return [text(invoke(['atomo','--','errors','--after-reload',*a['after_reload']]) if a.get('after_reload') else invoke(['errors']))]
    if name=='logs':return [text(invoke(['logs','--tail',str(min(max(a.get('tail',40),1),200))]))]
    if name=='capture':
        dest=LOG/'incoming.png'
        dest.unlink(missing_ok=True)
        args=['screenshot','--out',str(dest)]
        for k in ['at','rot','target','distance','client']:
            if k in a:args+=['--'+k,str(a[k])]
        r=invoke(args,timeout=110)
        if r['exit']!=0 or not dest.exists():return [text(r)]
        b=dest.read_bytes();dest.unlink()
        return picture(b)
    raise ValueError('Unknown tool')
from surfaces import Browser
def request(origin,slot,route):
    req=route.request;u=urlparse(req.url)
    if not req.url.startswith(origin+'/') or req.method!='GET':return route.abort()
    f=unquote(u.path[1:]) or 'index.html'
    try:
        src=path(WORK,'dist/'+f)
        if src.stat().st_size>=25*1024*1024:raise ValueError('Split runtime assets into files below 25 MiB each')
        blob=src.read_bytes()
        policy="default-src 'self' blob: data:; connect-src 'self' "+origin.replace("http://","ws://")+"/room blob: data:; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; frame-src 'none'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"
        route.fulfill(status=200,body=blob,content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream',headers={'Cache-Control':'no-store','Content-Security-Policy':policy})
    except (ValueError,OSError) as exc:
        route.fulfill(status=404,body='Not available')
def tool(n,desc,props=None,required=None):
    return {'name':n,'description':desc,'inputSchema':{'type':'object','properties':props or {},'required':required or [],'additionalProperties':False},'annotations':{'openWorldHint':False,'destructiveHint':False}}
S={'type':'string'};N={'type':'number'};I={'type':'integer'};B={'type':'boolean'}
PATHS={'type':'array','items':S,'minItems':1,'maxItems':36}
methods=[tool('time_left','Get this request’s time budget and elapsed seconds. All project responses include timing.')]
if KIND=='vm':
    methods+= [
      tool('push','Deploy one or more named files, relative to your working directory, to the real running editor using virtualmatter push. Save the files in the workspace first. No auto-sync.',{'paths':PATHS},['paths']),
      tool('run_lua','Execute an immediate Lua inspection or editing command in the live editor using virtualmatter run-lua. Returns the result and errors. Target server by default. Exit 3 means unknown outcome, check first.',{'code':S,'target':{'enum':['server','client'],'type':'string'},'client':S},['code']),
      tool('errors','Check server and client engine errors, optionally waiting for named script reloads.',{'after_reload':PATHS}),
      tool('capture','Virtual Matter screenshot. Optional at = "x,y,z" and rot = "yaw,pitch,roll" in degrees, or target an object id/name. Optional client string is a connected client id. Returns a live image.',{'at':S,'rot':S,'target':S,'distance':N,'client':S}),
      tool('logs','Recent engine log lines, up to 200.',{'tail':I}),
      tool('fetch','Download specific NEW files saved by the engine to the local project. Existing local files are not overwritten.',{'paths':PATHS},['paths']),
      tool('read_synced','Read text from a file in the CLI mirror as of the most recent push or fetch.',{'path':S},['path'])]
else:
    methods+=[
     tool('preview','Test dist/index.html live with Chromium at 1280×720. reload=true loads the latest files, otherwise the browser state persists. Optional js evaluates JavaScript inside your web page. Optional actions run in sequence after js. Returns a screenshot and console. Static site uses a local HTTP origin, offline.',{'reload':B,'js':S,'actions':{'type':'array','items':{'type':'object','properties':{'op':{'type':'string','enum':['press','down','up','click','move','mouseDown','mouseUp','wait']},'x':N,'y':N,'key':S,'ms':I,'steps':I},'required':['op']}},'wait_ms':I,'image':B}),
     tool('errors','Read the current preview’s latest console and browser errors.')]
actions=next((x for x in methods if x["name"]=="preview"),None)
if actions:
    actions["inputSchema"]["properties"].update(player={"type":"integer","enum":[1,2]},close=B)
    actions["description"]+=" Use player 1 or 2 for separate contexts. close=true disconnects that browser. Local WebSocket transport at /room forwards messages to the other connected peer."
    methods[-1]["inputSchema"]["properties"]["player"]={"type":"integer","enum":[1,2]}
else:
    methods.append(tool('guest','Open the running project as a signed-out visitor in a separate browser. Optional player 1 or 2, reload, close, image, wait_ms, keyboard/mouse actions using canvas coordinates. Allow loading time, retry without reloading. Click the center of the canvas to focus. This cannot operate authoring tools or accounts.',{'reload':B,'close':B,'player':{'type':'integer','enum':[1,2]},'actions':{'type':'array','items':{'type':'object','properties':{'op':{'type':'string','enum':['press','down','up','click','move','mouseDown','mouseUp','wait']},'x':N,'y':N,'key':S,'ms':I,'steps':I},'required':['op']}},'wait_ms':I,'image':B}))
for method in methods:
    if method['name'] not in ['guest','preview']:continue
    props=method['inputSchema']['properties']
    props['device']={'type':'string','enum':['desktop','portrait','landscape']}
    ops=props['actions']['items']['properties']
    ops['op']['enum'].extend(['tap','swipe'])
    ops.update(to_x=N,to_y=N,x2=N,y2=N,to_x2=N,to_y2=N,hold_ms=I)
    method['description']+=' Use device=portrait or landscape for touch. Changing device opens a fresh player. Coordinates are relative to the screenshot. tap at x,y or swipe x,y to to_x,to_y over ms, then hold_ms. Include x2,y2,to_x2,to_y2 for a second simultaneous finger.'
def run():
    preview=None
    for raw in sys.stdin:
        msg=json.loads(raw);m=msg.get('method');a=msg.get('params',{})
        if 'id' not in msg:continue
        if m=='initialize':v={'protocolVersion':a['protocolVersion'],'capabilities':{'tools':{}},'serverInfo':{'name':'project','version':'2.0'}}
        elif m=='tools/list':v={'tools':methods}
        elif m=='tools/call':
            name=a['name'];args=a.get('arguments') or {};start=time.time()
            data={'tool':name,'args':args,'started':start,**timing()};err=False
            try:
                if not data['remaining_s']:raise ValueError('This request has ended')
                if name=='time_left':items=[]
                elif name==('guest' if KIND=='vm' else 'preview'):
                    if not preview:preview=Browser(KIND,BASE,request)
                    data2,img=preview.act(args)
                    items=[text(data2)]
                    if img:items+=picture(img)
                elif KIND=='vm':items=vm(name,args)
                elif name=='errors':items=[text((preview.events.get(args.get('player',1),[]) if preview else [])[-40:])]
                else:raise ValueError('Unknown tool')
            except Exception as exc:
                items=[text(clean(str(exc)[:1800]))];err=True
            items.append(text(timing()))
            data.update({'duration':round(time.time()-start,3),'failed':err,'results':[i['text'] for i in items if i['type']=='text']})
            emit(LOG/'activity.jsonl',data)
            v={'content':items,'isError':err}
        else:v={}
        print(json.dumps({'jsonrpc':'2.0','id':msg['id'],'result':v}),flush=True)
    if preview:preview.close()
if __name__=='__main__':run()
