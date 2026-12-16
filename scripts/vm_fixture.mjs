// Synthetic service replies for the published CLI integration test only.
// There is no fall-through to the real fetch or to a network transport.
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import assert from 'node:assert/strict';

const profile = process.env.VIRTUALMATTER_CONFIG_DIR;
const root = (file) => path.join(profile, file);
const origin = 'https://service.invalid';
assert.equal(process.env.VIRTUALMATTER_API_BASE, origin);
assert.equal(fs.readFileSync(root('test-only'), 'utf8'), 'simulation');
const trace = (label) => fs.appendFileSync(root('trace'), label + '\n');
net.Socket.prototype.connect = function () {
  trace('unexpected socket');
  throw new Error('No network is available in this test');
};

const editor = '11111111-2222-4333-8444-555555555555';
const session = '/s/test-session/api/montage/' + editor;
const file = root('saved-source');
const engine = (value) => Response.json({ output: JSON.stringify(value) });
let frames = 100;
globalThis.fetch = async (input, options = {}) => {
  const url = new URL(input);
  const event = (options.method || 'GET') + ' ' + url.pathname;
  const mode = fs.readFileSync(root('scenario'), 'utf8');
  assert.equal(url.origin, origin);
  switch (event) {
    case 'GET /api/v1/me':
      trace('identity');
      return Response.json({ name: 'sample' });
    case 'POST /api/v1/montages': {
      const job = JSON.parse(options.body);
      assert.equal(job.name, 'MB contract-test');
      trace('make');
      return Response.json({
        id: 'simulated',
        region: job.region,
        name: job.name,
        make_framing_id: editor,
      });
    }
    case 'POST /api/v1/framings/' + editor + '/session':
      trace('session');
      return Response.json({ session_id: 'test-session', voxel_host: 'service.invalid' });
    case 'GET /AGENTS.md':
      return new Response('# Test guide');
    case 'GET /api/v1/framings/' + editor + '/engine-restarts':
      return Response.json({ restarts: [] });
    case 'GET ' + session + '/files':
      trace('list');
      return Response.json({ files: [], truncated: false });
    case 'PUT ' + session + '/files/content/World.lua':
      trace('write');
      fs.writeFileSync(file, options.body);
      return Response.json({ etag: 'sample' });
    case 'GET ' + session + '/files/content/World.lua':
      trace('read');
      return new Response(fs.readFileSync(file), { headers: { etag: 'sample' } });
    case 'POST ' + session + '/engine/run-lua': {
      const { code, target } = JSON.parse(options.body);
      assert.equal(target, 'server');
      if (code.includes('Time.appFrame')) {
        trace('advance');
        frames += 60;
        return engine({ result: [0, frames, frames / 60, frames / 60, frames, 0] });
      }
      if (code === 'return AE:GetVersion()') {
        trace('version');
        return engine({ result: ['simulation'] });
      }
      assert.ok(code.includes('Benchmark Root') && code.includes('World.lua'));
      trace('attach');
      if (mode === 'unknown') return Response.json({ detail: 'test' }, { status: 504 });
      if (mode === 'lua-error') return engine({ error: ['simulated error'] });
      return engine({ result: ['attached'] });
    }
    case 'GET ' + session + '/engine/errors':
      trace('errors');
      return engine({ server_errors: mode === 'engine-error' ? ['test message'] : [], client_errors: [] });
    case 'POST ' + session + '/engine/screenshot': {
      const pose = JSON.parse(options.body);
      const fields = ['pos_x', 'pos_y', 'pos_z', 'rot_x', 'rot_y', 'rot_z'];
      trace('capture ' + fields.map((x) => pose['camera_' + x]).join(','));
      return new Response(fs.readFileSync(root('test-pattern.png')), {
        headers: { 'content-type': 'image/png' },
      });
    }
    default:
      trace('unexpected fetch');
      throw new Error('Unrecognized fixture request ' + event);
  }
};
