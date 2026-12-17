"""Loopback transport for the conventional web environment. No world logic."""
from __future__ import annotations
import threading,time
from websockets.sync.server import serve
from websockets.exceptions import ConnectionClosed
from urllib.parse import urlparse
class Room:
 def __init__(self):
  self.clients=set()
  self.guard=threading.RLock()
  self.count=0
  self.bytes=0
  self.server=serve(self.handle,'127.0.0.1',0,max_size=262144,compression=None,close_timeout=2,open_timeout=12,server_header=None)
  self.port=self.server.socket.getsockname()[1]
  self.origin=f'http://127.0.0.1:{self.port}'
  self.ws=f'ws://127.0.0.1:{self.port}/room'
  self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
  self.thread.start()
 def handle(self,client):
  if client.request.path!='/room' or client.request.headers.get('Origin')!=self.origin:
   client.close(1008,'Local project only')
   return
  with self.guard:
   if len(self.clients)>=2:
    client.close(1008,'Only two clients')
    return
   self.clients.add(client)
  try:
   for raw in client:
    with self.guard:
     self.count+=1
     self.bytes+=len(raw.encode() if isinstance(raw,str) else raw)
     others=set(self.clients)-{client}
    for other in others:
     try:other.send(raw)
     except ConnectionClosed:pass
  except ConnectionClosed:pass
  finally:
   with self.guard:self.clients.discard(client)
 def stats(self):
  with self.guard:return {'clients':len(self.clients),'messages':self.count,'bytes':self.bytes}
 def close(self):
  self.server.shutdown()
  with self.guard:clients=list(self.clients)
  for c in clients:
   try:c.close(1001)
   except ConnectionClosed:pass
  self.thread.join(timeout=3)
