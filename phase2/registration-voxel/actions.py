"""Reduce a completed headless session to a credential-free activity ledger."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse, csv, io, json, os, re, hashlib, random
def digest(b):return hashlib.sha256(b).hexdigest()
def classification(item):
    t=item['type']
    if t=='file_change':return 'implement','edit'
    if t=='mcp_tool_call':
        name=item['tool']
        group={'capture':'inspect','preview':'inspect','guest':'inspect','logs':'diagnose','errors':'diagnose','time_left':'budget','push':'deploy','fetch':'deploy','read_synced':'diagnose'}
        if name=='run_lua':
            c=item['arguments'].get('code','')
            if re.search(r':(CreateObject|InsertPrefab|AddComponent|AddScript|Save\w*|Destroy|RemoveComponent|Set[A-Z]\w*)\(|\.save\s*=',c):return 'implement','run_lua'
            return 'inspect','run_lua'
        return group.get(name,'other'),name
    c=item.get('command','')
    if re.search(r'(?i)build\.sh|npm (?:run )?(?:install|build)|npm ci|esbuild .*(?:--bundle|--outfile)|\.\/build\b',c):return 'build','shell'
    if re.search(r'(?i)apply_patch|write_text\(|write_bytes\(|\btee |(?:cat|echo|printf)[^;\n]*\s>(?:>|[^&])|sed -i|writeFile|\bmkdir |<<.?(PY|EOF|JS)\b.*(?:\.write|open\(.{0,80},.?.?w)',c,re.S):return 'implement','shell'
    if re.search(r'(?i)AGENTS\.md|apiEmmy|skills/|node_modules/three/|sdk|README|--help|\.d\.ts\b',c):return 'docs','shell'
    if re.search(r'(?i)\b(test|check|replay|inspect|verify|audit|smoke|route|simulate)\w*\.(?:mjs|js|cjs|py|lua)\b|node --check',c):return 'diagnose','shell'
    return 'inspect','shell'

def summarize(base,n,out):
    d=base/'telemetry'/f'turn-{n:02d}'
    events=[json.loads(i) for i in (d/'activity.jsonl').read_text().splitlines()]
    result=json.loads((d/'result.json').read_text())
    out.mkdir(exist_ok=True,parents=True)
    records=[];seen={};debug=[]
    for row in events:
        ev=row['event'];item=ev.get('item',{});typ=item.get('type','')
        if ev['type']=='item.started':seen[item['id']]=row['elapsed_s'];continue
        if ev['type']!='item.completed' or typ not in ('command_execution','file_change','mcp_tool_call'):continue
        category,tool=classification(item)
        request=(item.get('command') or json.dumps(item.get('arguments',{}),sort_keys=True))
        number=len(records)+1
        status=item.get('status') or 'unreported'
        err=item.get('exit_code')
        note=''
        if typ=='mcp_tool_call':
            texts=[i.get('text','') for i in (item.get('result') or {}).get('content',[]) if i.get('type')=='text']
            for text in texts:
                try:dic=json.loads(text)
                except (ValueError,TypeError):continue
                if isinstance(dic,dict) and 'exit' in dic:err=dic['exit']
                if isinstance(dic,dict) and 'capture' in dic:note='image'
            if item.get('error'):status='transport error'
        seconds=row['elapsed_s']
        begin=seen.get(item['id'])
        records.append(dict(no=number,tool=tool,category=category,begin_s=begin,end_s=seconds,elapsed_s=None if begin is None else round(seconds-begin,3),status=status,cli_exit=err,note=note))
        debug.append([number,category,tool,request[:260]])
    cols='no tool category begin_s end_s elapsed_s status cli_exit note'.split()
    with (out/'activity.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cols); writer.writeheader(); writer.writerows(records)
    selected=sorted(random.Random(15001+n).sample(range(len(debug)),min(6 if n==1 else 2,len(debug))))
    (d/'private-classification-sample.json').write_text(json.dumps([debug[k] for k in selected],indent=2))
    changes=json.loads((d/'change.json').read_text()); files={}
    for name in changes['added_or_changed']:
        src=d/'created'/name
        if src.suffix not in ('.js','.cjs','.mjs','.lua','.ts','.html','.css','.sh','.tsx','.json','.md','.py','.glsl','.vert','.frag') or name.endswith('package-lock.json') or name.startswith(('dist/','tmp/','node_modules/')):continue
        data=src.read_bytes()
        files[name]={'bytes':len(data),'lines':len(data.splitlines()),'sha256':digest(data)}
    docs={k:v for k,v in files.items() if k.endswith(('.md','.json'))}
    code={k:v for k,v in files.items() if k not in docs}
    captures=[s for s in records if s['note']=='image']
    tools=Counter(s['tool'] for s in records)
    groups=Counter(s['category'] for s in records)
    seconds=defaultdict(float)
    for s in records:seconds[s['category']]+=s['elapsed_s'] or 0
    body={k:result.get(k) for k in ('kind','task','turn','start','ended','model','cli','effort','user_sha256','prompt_sha256','duration','timeout','exit','usage','bridge_sha256')}
    body.update(dict(changed_code_lines=sum(d['lines'] for d in code.values()),changed_code_bytes=sum(d['bytes'] for d in code.values()),docs_and_metadata_lines=sum(d['lines'] for d in docs.values()),allocated_seconds=result['until']-result['start'],actions=len(records),tools=tools,category=groups,tool_seconds={k:round(v,3) for k,v in seconds.items()},tool_failures=sum(bool(s['cli_exit']) or s['status'] in ('failed','transport error') for s in records),screenshots=len(captures),first_screenshot_s=captures[0]['end_s'] if captures else None,changed_source_files=files,changed_source_lines=sum(d['lines'] for d in files.values()),changed_source_bytes=sum(d['bytes'] for d in files.values()),audit_events=[k+1 for k in selected]))
    (out/'session.json').write_text(json.dumps(body,indent=2)+'\n')
    print(body['kind'],body['duration'],tools,body['usage'],body['changed_source_lines'])
    return body
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--base',required=True,type=Path)
    p.add_argument('--turn',default=1,type=int)
    p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    summarize(a.base,a.turn,a.out)

