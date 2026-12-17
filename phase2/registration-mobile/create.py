"""Run one creation request with a separate supported Codex CLI process and immutable capture."""
from pathlib import Path
import os,json,shutil,time,subprocess as sp,sys,signal,hashlib,datetime as dt,threading,shlex
from brief import COMMON,VM,THREE,request
DIR=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def write(f,obj):
    tmp=f.with_suffix('.partial')
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');os.replace(tmp,f)
def manifest(base):
    result={}
    for d,ds,fs in os.walk(base):
        ds[:]=[k for k in ds if k not in ('node_modules','tmp','.git') and not k.startswith('.')]
        for f in fs:
            p=Path(d)/f
            if p.is_symlink() or not p.is_file():continue
            with p.open('rb') as stream:result[p.relative_to(base).as_posix()]=hashlib.file_digest(stream,'sha256').hexdigest()
    return result
def snapshot(base,dest,old):
    files=manifest(base)
    write(dest/'after.json',files)
    changed=[k for k in files if old.get(k)!=files[k]]
    removed=[k for k in old if k not in files]
    for k in changed:
        src=base/k;target=dest/'created'/k
        assert src.resolve().is_relative_to(base.resolve()) and not src.is_symlink()
        target.parent.mkdir(parents=True,exist_ok=True)
        if sys.platform=="darwin" and src.stat().st_size>1048576:sp.run(["cp","-c",src,target],check=True)
        else:shutil.copyfile(src,target)
        assert sha(target.read_bytes())==files[k]
    write(dest/'change.json',dict(added_or_changed=changed,removed=removed))
    return {'changed_files':len(changed),'removed_files':len(removed),'bytes_written_snapshot':sum((dest/'created'/k).stat().st_size for k in changed)}
def options():
    settings={
        'default_permissions':'"project"',
        'permissions.project.filesystem':'{":minimal"="read",":workspace_roots"="write","/opt/homebrew"="read","/usr"="read","/bin"="read","/System"="read","/Library/Developer/CommandLineTools"="read"}',
        'permissions.project.network.enabled':'false',
        'shell_environment_policy.inherit':'"core"',
        'shell_environment_policy.exclude':'["CODEX_HOME","GITHUB*","GH_*","*_KEY","*_TOKEN"]',
        'web_search':'"disabled"','project_doc_max_bytes':'0','approval_policy':'"never"',
        'model_reasoning_effort':'"high"','skills.config':'['+','.join('{path='+json.dumps(str(s))+',enabled=false}' for s in sorted((Path.home()/'.codex/skills').glob('*/SKILL.md')) if not s.parent.name.startswith('.'))+']',
    }
    return settings
def command(base,kind,thread=None,keep=False):
    params=options()
    params.update({'mcp_servers.project.command':json.dumps(sys.executable),
        'mcp_servers.project.args':json.dumps([str(DIR/'project.py'),str(base),kind]),
        'mcp_servers.project.env':'{HOME='+json.dumps(str(Path.home()))+',PATH="/opt/homebrew/bin:/bin:/usr/bin:/usr/sbin:/sbin"}',
        'mcp_servers.project.required':'true','mcp_servers.project.tool_timeout_sec':'160',
        'mcp_servers.project.default_tools_approval_mode':'"approve"'})
    args=['codex','exec']+(['resume'] if thread else [])+['--ignore-user-config','--skip-git-repo-check','--json','-m','gpt-6.3-astra','--enable','skip_host_skill_discovery']
    if not thread and not keep:args+=['--ephemeral']
    for k in ('hooks','plugins','multi_agent','apps','memories','image_generation'):args+=['--disable',k]
    for k,v in params.items():args+=['-c',f'{k}={v}']
    if thread:args.append(thread)
    args.append('-')
    env=dict(PATH='/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin',HOME=str(base/'home'),USER=os.environ['USER'],CODEX_HOME=str(Path.home()/'.codex'),TMPDIR=str(base/'work/tmp'),LANG='en_US.UTF-8')
    return args,env
def clock(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
def launch(base,kind,task,turn,brief,minutes,keep=False,thread=None):
    assert kind in ('vm','three') and (turn==1)==(not thread)
    work=base/'work';data=base/'telemetry';dest=data/f'turn-{turn:02d}'
    assert work.exists() and not work.is_symlink() and (base/'home').is_dir()
    dest.mkdir(exist_ok=False)
    before=manifest(work)
    write(dest/'before.json',before)
    args,env=command(base,kind,thread,keep)
    start=time.time();until=start+minutes*60
    prompt=f'{brief}\n\n'+COMMON.format(start=clock(start),end=clock(until),minutes=minutes)+'\n\n'+(VM if kind=='vm' else THREE)+'\n'
    (dest/'prompt.txt').write_text(prompt)
    info={'kind':kind,'task':task,'turn':turn,'start':start,'until':until,'model':'gpt-6.3-astra','effort':'high','cli':sp.check_output(['codex','--version'],text=True).strip(),'user_sha256':sha(brief.encode()),'prompt_sha256':sha(prompt.encode()),'bridge_sha256':sha((DIR/'project.py').read_bytes())}
    write(data/'runtime.json',info);write(dest/'allocation.json',info)
    print(clock(start),kind,task,turn,'started',flush=True)
    timeout=threading.Event()
    usage=None;thread_id=None;calls={};last=''
    with (dest/'activity.jsonl').open('x') as out,(dest/'stderr.log').open('x') as err:
        proc=sp.Popen(args,cwd=work,env=env,text=True,stdin=sp.PIPE,stdout=sp.PIPE,stderr=err,start_new_session=True)
        def deadline():
            if proc.poll() is not None:return
            timeout.set()
            os.killpg(proc.pid,signal.SIGTERM)
            try:proc.wait(timeout=6)
            except sp.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL)
        timer=threading.Timer(max(0,until-time.time()),deadline)
        timer.start()
        proc.stdin.write(prompt);proc.stdin.close()
        try:
            for line in proc.stdout:
                now=time.time()
                try:event=json.loads(line)
                except json.JSONDecodeError:event={'type':'unknown','message':line}
                item=event.get('item',{});typ=event.get('type','')
                if typ=='thread.started':thread_id=event.get('thread_id')
                if typ=='turn.completed':usage=event.get('usage')
                if typ=='item.completed':
                    it=item.get('type','')
                    if it=='agent_message' and item.get('phase')!='commentary':last=item.get('text','')
                    if it in ('mcp_tool_call','command_execution','file_change','web_search','image_view','view_image'):
                        label=item.get('tool') or it
                        calls[label]=calls.get(label,0)+1
                        print(round(now-start,1),label,calls[label],item.get('status',''),flush=True)
                    if it=='mcp_tool_call' and item.get('result'):
                        for k in item['result'].get('content',[]):
                            if k.get('type')=='image':k.pop('data',None)
                print(json.dumps({'when':now,'elapsed_s':round(now-start,3),'event':event},ensure_ascii=False),file=out,flush=True)
            rc=proc.wait()
        finally:timer.cancel()
    end=time.time()
    outcome={**info,'thread':thread_id,'ended':end,'duration':round(end-start,3),'timeout':timeout.is_set(),'exit':rc,'usage':usage,'actions':calls}
    write(dest/'result.json',outcome)
    (dest/'handoff.md').write_text(last)
    outcome.update(snapshot(work,dest,before))
    write(dest/'result.json',outcome)
    print('Ended',kind,clock(end),rc,outcome['duration'],calls,outcome['changed_files'],flush=True)
    return outcome
if __name__=='__main__':
    os.umask(0o077)
    raise SystemExit('Use the paired runner in run.py')

