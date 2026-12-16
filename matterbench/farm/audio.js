// Small synthesizer. Nothing is fetched and audio starts only after an explicit gesture.
export function sounds() {
  let ctx,
    bus,
    active = false;
  function note(t, d, freq, target, gain, wave = 'sine', vibrato = 0, phase = 0.16) {
    const src = ctx.createOscillator(),
      amp = ctx.createGain();
    src.type = wave;
    src.frequency.setValueAtTime(freq, t);
    src.frequency.exponentialRampToValueAtTime(target, t + d);
    if (vibrato) {
      const lfo = ctx.createOscillator(),
        depth = ctx.createGain();
      lfo.frequency.value = 6;
      depth.gain.value = vibrato;
      lfo.connect(depth);
      depth.connect(src.frequency);
      lfo.start(t);
      lfo.stop(t + d);
    }
    amp.gain.setValueAtTime(0.0001, t);
    amp.gain.exponentialRampToValueAtTime(gain, t + Math.max(0.009, phase * d));
    amp.gain.setTargetAtTime(gain * 0.69, t + d * 0.44, d * 0.21);
    amp.gain.exponentialRampToValueAtTime(0.0001, t + d);
    src.connect(amp);
    amp.connect(bus);
    src.start(t);
    src.stop(t + d + 0.03);
  }
  function play(kind) {
    if (!active) return;
    const t = ctx.currentTime + 0.015;
    if (kind === 'cow') {
      note(t, 1.12, 154, 96, 0.177, 'triangle', 3);
      note(t, 1.14, 308, 194, 0.072, 'sine', 5);
      note(t, 0.84, 453, 236, 0.024, 'triangle', 6);
    } else if (kind === 'pig') {
      for (const dt of [0, 0.28]) {
        note(t + dt, 0.203, 205, 94, 0.104, 'triangle', 19, 0.085);
        note(t + dt, 0.174, 362, 157, 0.042, 'sawtooth', 22, 0.11);
      }
    } else if (kind === 'hen') {
      [0, 0.162, 0.52].forEach((dt, i) => {
        note(t + dt, i === 2 ? 0.29 : 0.128, 580 + i * 41, 372, 0.087, 'triangle', 28, 0.14);
        note(t + dt, i === 2 ? 0.23 : 0.085, 1110, 793, 0.018, 'sine', 45);
      });
    } else {
      note(t, 0.22, 480, 621, 0.08);
      note(t + 0.079, 0.28, 720, 860, 0.06);
    }
  }
  async function toggle() {
    if (!ctx) {
      ctx = new AudioContext();
      bus = ctx.createGain();
      bus.gain.value = 0.62;
      const filter = ctx.createBiquadFilter();
      filter.type = 'lowpass';
      filter.frequency.value = 2230;
      bus.connect(filter);
      filter.connect(ctx.destination);
    }
    if (active) await ctx.suspend();
    else await ctx.resume();
    active = ctx.state === 'running';
    if (active) play('cow');
    return active;
  }
  return { toggle, play };
}
