// Static exports use the original tab channel. Only the local replay service sets data-shared.
export function playerLink(id) {
  if (!document.documentElement.hasAttribute('data-shared'))
    return new BroadcastChannel('world-' + location.pathname + '-' + (id || 'local'));

  const target = new URL('session', location.href);
  target.protocol = 'ws:';
  const socket = new WebSocket(target);
  let epoch = null;
  let pending = null;
  const link = {
    onmessage: null,
    postMessage(data) {
      if (data.op === 'leave') return socket.close();
      if (epoch === null) {
        pending = data;
      } else if (socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({ ...data, epoch }));
      }
    },
  };
  socket.onmessage = ({ data: text }) => {
    const data = JSON.parse(text);
    epoch = data.epoch;
    if (data.op === 'ready') {
      if (pending) link.postMessage({ ...pending, op: 'join' });
      pending = null;
    } else if (data.op !== 'ack') {
      link.onmessage?.({ data });
    }
  };
  socket.onclose = ({ code, reason }) => {
    link.onmessage?.({ data: { op: 'leave' } });
    document.getElementById('goal').textContent =
      code === 1008 ? reason : 'Local session ended. Reload to reconnect.';
    document.getElementById('join').hidden = true;
  };
  return link;
}
