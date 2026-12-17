"""Independent browser contexts for the ordinary preview and signed-out hosted player."""
import json,re,time
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
from relay import Room

def gesture(p,action,box):
 # All input stays in the game rectangle. A fresh CDP session is released after each gesture.
 def point(x,y):
  return (min(max(4,float(action[x])),box['width']-5)+box.get('x',0),
          min(max(4,float(action[y])),box['height']-5)+box.get('y',0))
 a=point('x','y')
 if action['op']=='tap':
  p.touchscreen.tap(*a)
  return
 pairs=[(a,point('to_x','to_y'))]
 if 'x2' in action:pairs.append((point('x2','y2'),point('to_x2','to_y2')))
 cdp=p.context.new_cdp_session(p)
 def send(op,pts):cdp.send('Input.dispatchTouchEvent',dict(type=op,touchPoints=pts))
 def contacts(ratio):
  return [dict(id=i,x=a[0]+(b[0]-a[0])*ratio,y=a[1]+(b[1]-a[1])*ratio,radiusX=3,radiusY=3,force=.78) for i,(a,b) in enumerate(pairs,1)]
 try:
  send('touchStart',contacts(0)[:1])
  if len(pairs)==2:send('touchStart',contacts(0))
  steps=max(2,min(40,int(action.get('steps',8))))
  delay=max(20,min(6000,int(action.get('ms',450))))/steps
  for i in range(1,steps+1):
   p.wait_for_timeout(delay)
   send('touchMove',contacts(i/steps))
  p.wait_for_timeout(max(0,min(10000,int(action.get('hold_ms',0)))))
 finally:
  try:send('touchEnd',[])
  finally:cdp.detach()
def drive(p,acts,vm=False,box=None,frame=None):
 for action in acts[:60]:
  op=action['op']
  if op=='wait':
   p.wait_for_timeout(min(max(action['ms'],0),10000))
   continue
  if op in ['tap','swipe']:
   if vm and (urlparse(p.url).hostname!='play.virtualmatter.ai' or not frame or not box):
    raise ValueError('Public player unavailable')
   gesture(p,action,box if vm else p.viewport_size)
   continue
  if vm:
   if urlparse(p.url).hostname!='play.virtualmatter.ai':raise ValueError('Public player unavailable')
   if op in ['click','move']:
    x=min(max(4,action['x']),box['width']-5)+box['x']
    y=min(max(4,action['y']),box['height']-5)+box['y']
   else:
    # Input is accepted only with the nested game canvas focused. No account or chat operations.
    if not frame or not p.evaluate("document.activeElement?.tagName==='IFRAME'") or not frame.evaluate("""!['INPUT','TEXTAREA'].includes(document.activeElement?.tagName) && !document.activeElement?.isContentEditable"""):
     raise ValueError('Click the player canvas to focus it first.')
  elif op in ['click','move']:x,y=action['x'],action['y']
  if op in ['press','down','up']:
   key=action['key']
   if vm and not re.fullmatch('(?:[a-zA-Z0-9]|Space|Shift|Arrow(?:Up|Right|Down|Left)|PageUp|PageDown|Escape|Enter|Tab)',key):raise ValueError('Use standard player keys')
   getattr(p.keyboard,op)(key)
  elif op=='click':p.mouse.click(x,y)
  elif op=='move':p.mouse.move(x,y,steps=max(1,min(90,action.get('steps',1))))
  elif op=='mouseDown':p.mouse.down()
  elif op=='mouseUp':p.mouse.up()
  else:raise ValueError('Unknown action')
class Browser:
 def __init__(self,kind,base,respond=None):
  self.kind=kind
  self.vm=kind=='vm'
  self.base=base
  if self.vm:
   self.url=json.loads((base/'private/guest.json').read_text())['url']
   assert re.fullmatch('https://play[.]virtualmatter[.]ai/p/[A-Za-z0-9_-]+',self.url)
  else:
   self.room=Room()
   self.origin=self.room.origin
   self.url=self.origin+'/'
  self.pw=sync_playwright().start()
  self.browser=self.pw.chromium.launch(chromium_sandbox=True,args=['--enable-unsafe-swiftshader','--disable-background-networking'])
  self.pages={};self.events={};self.respond=respond;self.devices={}
 def log(self,slot,k,v):
  if self.vm:return
  if len(self.events[slot])<450:self.events[slot].append(dict(time=time.time(),type=k,message=str(v)[:1500]))
 def grant(self,sock):
  if sock.url==self.room.ws:return sock.connect_to_server()
  sock.close()
 def client(self,slot,device='desktop'):
  assert slot in [1,2]
  if slot not in self.pages:
   mobile=device!='desktop'
   width,height={'portrait':(390,844),'landscape':(844,390),'desktop':(1665,772) if self.vm else (1280,720)}[device]
   ctx=self.browser.new_context(viewport=dict(width=width,height=height),device_scale_factor=1,service_workers='block',accept_downloads=False,
      **(dict(is_mobile=True,has_touch=True,user_agent=self.pw.devices['Pixel 7']['user_agent']) if mobile else {}))
   self.devices[slot]=device
   self.events[slot]=[]
   if not self.vm:
    ctx.route('**/*',lambda route:self.respond(self.origin,slot,route))
    ctx.route_web_socket('**/*',self.grant)
   p=ctx.new_page()
   self.pages[slot]=p
   if not self.vm:
    p.on('pageerror',lambda e:self.log(slot,'error',str(e)))
    p.on('console',lambda e:self.log(slot,e.type,e.text))
   p.on('dialog',lambda d:d.dismiss())
   p.on('popup',lambda p:p.close())
  return self.pages[slot]
 def act(self,a):
  slot=a.get('player',1)
  if a.get('close',False):
   if slot in self.pages:self.pages.pop(slot).context.close()
   self.devices.pop(slot,None)
   return {'player':slot,'closed':True},None
  device=a.get('device',self.devices.get(slot,'desktop'))
  if slot in self.pages and device!=self.devices[slot]:
   self.pages.pop(slot).context.close()
  p=self.client(slot,device)
  if a.get('reload',False) or p.url=='about:blank':
   self.events[slot]=[]
   p.goto(self.url,wait_until='domcontentloaded',timeout=44000)
  data={'player':slot,'device':device}
  if self.vm:
   actual,expected=urlparse(p.url),urlparse(self.url)
   assert (actual.scheme,actual.netloc,actual.path.rstrip('/'))==(expected.scheme,expected.netloc,expected.path.rstrip('/'))
   def surface():
    for frame in p.frames:
     if frame==p.main_frame or urlparse(frame.url).hostname!='play.virtualmatter.ai':continue
     try:
      for loc in frame.locator('canvas').all()[:3]:
       rect=loc.bounding_box(timeout=1800)
       if rect and rect['width']>=240 and rect['height']>=180:return frame,rect
     except Exception:continue
    return None,None
   f,bb=surface()
   if not f:
    p.wait_for_timeout(min(a.get('wait_ms',6500),12000))
    f,bb=surface()
   if not f:return {'player':slot,'status':'Loading the hosted player. Retry without reload.'},None
   data['canvas']=[int(bb['width']),int(bb['height'])]
   drive(p,a.get('actions',[]),True,bb,f)
  else:
   if a.get('js'):data['value']=str(p.evaluate(a['js']))[:4000]
   drive(p,a.get('actions',[]))
  p.wait_for_timeout(min(a.get('wait_ms',650),15000))
  shot=None
  if a.get('image',True):
   clip=None
   if self.vm:
    f,clip=surface()
    if not f:raise ValueError('Hosted player has no game surface')
   shot=p.screenshot(type='jpeg',quality=92,clip=clip,timeout=43000)
  if not self.vm:
   data.update(console=self.events[slot][-12:],title=p.title()[:180],transport=self.room.stats())
  return data,shot
 def close(self):
  try:self.browser.close()
  finally:
   self.pw.stop()
   if not self.vm:self.room.close()
