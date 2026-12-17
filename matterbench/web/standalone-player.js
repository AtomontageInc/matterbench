// Entry point for the published viewer only. Benchmarks use the original player.
const poster = document.getElementById('world-poster');
function still(message) {
  poster.querySelector('h1').textContent = message;
  if (!poster.querySelector('img')) {
    const frame = poster.querySelector('template');
    if (frame) frame.replaceWith(frame.content.cloneNode(true));
  }
  poster.hidden = false;
}

start().then(
  () => {
    const canvas = document.querySelector('canvas');
    poster.hidden = true;
    canvas.addEventListener('webglcontextlost', () => still('The graphics connection was lost'));
    canvas.addEventListener('webglcontextrestored', () => {
      poster.hidden = true;
    });
  },
  () => still('The 3D player could not start'),
);

// The public viewer reuses collision tests and actions from the controlled kit.
// Bind one pointer to each gesture so a camera swipe cannot steal the stick.
function enablePhone({ canvas, move, key, setView, has, current }) {
  if (!navigator.maxTouchPoints && !matchMedia('(any-pointer: coarse)').matches) return;
  const hud = document.getElementById('hud');
  const label = (id) => document.querySelector('[data-key="' + id + '"]');
  const mode = document.getElementById('mode');
  const full = document.getElementById('full');
  const join = document.getElementById('join');
  const goal = document.getElementById('goal');
  const stick = document.createElement('div');
  stick.className = 'move-stick';
  stick.setAttribute('role', 'group');
  stick.setAttribute('aria-label', 'Drag the stick to walk');
  stick.innerHTML = '<i></i>';
  const thumb = stick.firstElementChild;
  const tip = document.createElement('div');
  tip.className = 'mobile-tip';
  tip.textContent = 'Left stick to walk · Swipe to look';
  hud.classList.add('phone');
  hud.append(stick, tip);
  if (!document.fullscreenEnabled) full.hidden = true;
  if (!join.hidden) join.textContent = 'Join ↗';
  // Explain the kit's existing actions without changing the saved world or brief.
  goal.textContent = goal.textContent
    .replace(/^Explore with WASD\.$/, '')
    .replace('Press E to switch the beacon.', 'Tap the light button to switch the beacon.')
    .replace('Open a second tab.', 'Tap Join for a second player.')
    .replace(' R restarts.', '')
    .replace(' N for night, E for the train, F for hatches.', '')
    .replace(' N for night, E for the train.', '')
    .replace('W to descend. E to board, E to start, E to leave. S to climb.',
      'Walk down to the platform. Tap Board, then Start. Get off at the next station.');
  label('f').textContent = 'Hatch';
  label('r').textContent = 'Reset';
  label('r').onclick = () => {
    stop();
    key('r');
    setView('walk');
  };
  let finger = null, look = null, x = 0, y = 0, sideways = 0, forward = 0;
  let previous, handle = 0;
  const setLabel = (el, text) => {
    if (el.textContent !== text) el.textContent = text;
  };
  function update() {
    const { view, aboard, atEnd, moving, on, night } = current();
    stick.hidden = view !== 'walk' || aboard;
    if (stick.hidden && finger !== null) stop();
    if (has('ride')) {
      setLabel(label('e'), !aboard ? 'Board' : moving ? 'Riding' : atEnd ? 'Get off' : 'Start');
      label('e').disabled = moving;
    } else if (has('toggle')) setLabel(label('e'), on ? 'Light off' : 'Light on');
    if (has('night')) setLabel(label('n'), night ? 'Day' : 'Night');
  }
  function stop() {
    finger = null;
    sideways = forward = 0;
    thumb.style.transform = '';
    if (handle) cancelAnimationFrame(handle);
    handle = 0;
    previous = null;
  }
  function advance(t) {
    const { view, yaw, aboard } = current();
    if (finger === null || view !== 'walk' || aboard) return stop();
    const d = 2.85 * Math.min(.055, Math.max(0, (t - (previous ?? t)) / 1000));
    previous = t;
    if (d && (forward || sideways)) {
      move(d * (sideways * Math.cos(yaw) - forward * Math.sin(yaw)),
           d * (-sideways * Math.sin(yaw) - forward * Math.cos(yaw)));
    }
    handle = requestAnimationFrame(advance);
  }
  function position(e) {
    const bounds = stick.getBoundingClientRect();
    const r = bounds.width * .32;
    const dx = e.clientX - (bounds.x + bounds.width / 2);
    const dy = e.clientY - (bounds.y + bounds.height / 2);
    const size = Math.hypot(dx, dy);
    const scale = size < 5 ? 0 : 1 / Math.max(r, size);
    sideways = dx * scale;
    forward = -dy * scale;
    thumb.style.transform = `translate(${sideways * r}px, ${-forward * r}px)`;
  }
  stick.onpointerdown = (e) => {
    if (finger !== null) return;
    e.preventDefault();
    finger = e.pointerId;
    stick.setPointerCapture(finger);
    tip.hidden = true;
    position(e);
    handle = requestAnimationFrame(advance);
  };
  stick.onpointermove = (e) => { if (e.pointerId === finger) position(e); };
  stick.onpointerup = stick.onpointercancel = stick.onlostpointercapture =
    (e) => { if (e.pointerId === finger) stop(); };
  const begin = canvas.onpointerdown, drag = canvas.onpointermove, end = canvas.onpointerup;
  canvas.onpointerdown = (e) => {
    if (look !== null) return;
    look = e.pointerId;
    x = e.clientX;
    y = e.clientY;
    begin(e);
  };
  canvas.onpointermove = (e) => {
    if (look !== e.pointerId) return;
    drag({ movementX: e.clientX - x, movementY: e.clientY - y });
    x = e.clientX;
    y = e.clientY;
  };
  function stopLook() {
    look = null;
    end();
  }
  canvas.onpointercancel = canvas.onpointerup = canvas.onlostpointercapture =
    (e) => { if (look === e.pointerId) stopLook(); };
  for (const event of ['blur', 'resize', 'pagehide', 'visibilitychange']) {
    (event === 'visibilitychange' ? document : window).addEventListener(event, () => {
      stop();
      stopLook();
    });
  }
  setView('walk');
  update();
  // Train arrival and remote-player resets can happen without a local tap.
  const watcher = new MutationObserver(update);
  for (const el of [mode, document.getElementById('state')]) watcher.observe(el, { childList: true });
}
