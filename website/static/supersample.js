// PURPOSE: 16-sample super-sampling renderer and image comparison.
// Two demos share one file: (1) a live game-like WebGL2 scene that renders
// each output pixel with either 1 centre sample (before) or 16 jittered samples
// downsampled by average or median (after); (2) a recorded showcase image
// downsampled from a 4x lower resolution with the same 16-texel average/median
// filter, shown before vs after. No recorded image file is changed.
(function () {
  "use strict";

  function median16(values) {
    const copy = values.slice().sort(function (a, b) { return a - b; });
    return (copy[7] + copy[8]) / 2;
  }

  // ---- 1. Live game-like WebGL2 scene with 16-sample shader ----
  const sceneCanvas = document.querySelector("[data-supersample-scene]");
  if (sceneCanvas) {
    const gl = sceneCanvas.getContext("webgl2", { antialias: false, preserveDrawingBuffer: true });
    const status = document.querySelector("[data-supersample-scene-status]");
    if (!gl) {
      if (status) status.textContent = "WebGL2 is not available in this browser.";
    } else {
      const vertex = `#version 300 es
      in vec2 aPos;
      out vec2 vUv;
      void main(){ vUv = aPos*0.5+0.5; gl_Position = vec4(aPos,0.0,1.0); }`;
      const fragment = `#version 300 es
      precision highp float;
      in vec2 vUv;
      out vec4 outColor;
      uniform vec2 uRes;
      uniform float uMode; // 0 before, 1 average, 2 median
      uniform float uTime;
      const vec3 CENTERS[9] = vec3[9](
        vec3(-2.4,0.9,0.0), vec3(-0.6,1.2,0.6), vec3(1.2,0.8,-0.4),
        vec3(2.8,1.4,0.8), vec3(-1.6,0.6,-1.8), vec3(0.2,1.0,-2.2),
        vec3(1.8,0.7,2.0), vec3(-3.0,0.7,2.2), vec3(3.2,0.9,-1.8));
      const vec3 SIZES[9] = vec3[9](
        vec3(0.6,0.9,0.6), vec3(0.5,1.2,0.5), vec3(0.7,0.8,0.7),
        vec3(0.6,1.4,0.6), vec3(0.5,0.6,0.5), vec3(0.6,1.0,0.6),
        vec3(0.5,0.7,0.5), vec3(0.6,0.7,0.6), vec3(0.5,0.9,0.5));
      bool hitBox(vec3 ro, vec3 rd, vec3 c, vec3 s, out float t, out vec3 n){
        vec3 inv = 1.0 / rd;
        vec3 t0 = (c - s - ro) * inv;
        vec3 t1 = (c + s - ro) * inv;
        vec3 tmin = min(t0, t1);
        vec3 tmax = max(t0, t1);
        float tn = max(max(tmin.x, tmin.y), tmin.z);
        float tf = min(min(tmax.x, tmax.y), tmax.z);
        if (tf < max(tn, 0.0)) return false;
        t = tn > 0.0 ? tn : tf;
        if (t <= 0.0) return false;
        vec3 p = ro + rd * t - c;
        vec3 a = abs(p) / s;
        if (a.x >= a.y && a.x >= a.z) n = vec3(sign(p.x), 0.0, 0.0);
        else if (a.y >= a.z) n = vec3(0.0, sign(p.y), 0.0);
        else n = vec3(0.0, 0.0, sign(p.z));
        return true;
      }
      vec3 scene(vec2 uv){
        vec2 p = uv * 2.0 - 1.0;
        p.x *= uRes.x / uRes.y;
        float ang = 0.35 + 0.12 * sin(uTime * 0.35);
        vec3 ro = vec3(sin(ang) * 7.5, 3.4, cos(ang) * 7.5);
        vec3 target = vec3(0.0, 1.0, 0.0);
        vec3 f = normalize(target - ro);
        vec3 r = normalize(cross(f, vec3(0.0, 1.0, 0.0)));
        vec3 u = cross(r, f);
        vec3 rd = normalize(p.x * r + p.y * u + 1.7 * f);
        vec3 sunDir = normalize(vec3(0.4, 0.8, 0.3));
        vec3 sky = mix(vec3(0.03, 0.06, 0.10), vec3(0.28, 0.42, 0.52), clamp(rd.y * 1.4 + 0.15, 0.0, 1.0));
        sky += vec3(0.9, 0.75, 0.45) * pow(max(dot(rd, sunDir), 0.0), 180.0);
        float bestT = 1e6;
        vec3 col = sky;
        // ground plane y = 0
        if (rd.y < -0.001) {
          float tg = -ro.y / rd.y;
          if (tg > 0.0 && tg < bestT) {
            bestT = tg;
            vec3 gp = ro + rd * tg;
            float grid = 0.5 + 0.5 * step(0.5, fract(gp.x) + fract(gp.z));
            col = mix(vec3(0.10, 0.16, 0.13), vec3(0.14, 0.22, 0.17), grid);
          }
        }
        for (int i = 0; i < 9; i++) {
          float tb; vec3 nb;
          if (hitBox(ro, rd, CENTERS[i], SIZES[i], tb, nb) && tb < bestT) {
            bestT = tb;
            float light = 0.35 + 0.65 * max(dot(nb, sunDir), 0.0);
            vec3 base = mix(vec3(0.75, 0.42, 0.26), vec3(0.30, 0.72, 0.68), fract(float(i) * 0.37));
            col = base * light;
          }
        }
        return col;
      }
      void main(){
        vec2 uv = vUv;
        vec3 col;
        if (uMode < 0.5) {
          col = scene(uv);
        } else {
          vec3 samples[16];
          int k = 0;
          for (int y = 0; y < 4; y++) {
            for (int x = 0; x < 4; x++) {
              vec2 off = (vec2(float(x), float(y)) + 0.5) / 4.0 - 0.5;
              samples[k++] = scene(uv + off / uRes);
            }
          }
          if (uMode < 1.5) {
            vec3 sum = vec3(0.0);
            for (int i = 0; i < 16; i++) sum += samples[i];
            col = sum / 16.0;
          } else {
            float rr[16]; float gg[16]; float bb[16];
            for (int i = 0; i < 16; i++) { rr[i] = samples[i].r; gg[i] = samples[i].g; bb[i] = samples[i].b; }
            // insertion sort each channel, then average the two middle values.
            for (int i = 1; i < 16; i++) {
              float vr = rr[i]; float vg = gg[i]; float vb = bb[i];
              int j = i - 1;
              while (j >= 0 && rr[j] > vr) { rr[j+1] = rr[j]; j--; }
              rr[j+1] = vr;
              j = i - 1;
              while (j >= 0 && gg[j] > vg) { gg[j+1] = gg[j]; j--; }
              gg[j+1] = vg;
              j = i - 1;
              while (j >= 0 && bb[j] > vb) { bb[j+1] = bb[j]; j--; }
              bb[j+1] = vb;
            }
            col = vec3((rr[7] + rr[8]) * 0.5, (gg[7] + gg[8]) * 0.5, (bb[7] + bb[8]) * 0.5);
          }
        }
        col = pow(clamp(col, 0.0, 1.0), vec3(0.4545));
        outColor = vec4(col, 1.0);
      }`;
      function compile(type, source) {
        const sh = gl.createShader(type);
        gl.shaderSource(sh, source);
        gl.compileShader(sh);
        if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
          throw new Error(gl.getShaderInfoLog(sh) || "shader compile error");
        }
        return sh;
      }
      try {
        const program = gl.createProgram();
        gl.attachShader(program, compile(gl.VERTEX_SHADER, vertex));
        gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fragment));
        gl.linkProgram(program);
        if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
          throw new Error(gl.getProgramInfoLog(program) || "program link error");
        }
        gl.useProgram(program);
        const buffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
        const loc = gl.getAttribLocation(program, "aPos");
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
        const uRes = gl.getUniformLocation(program, "uRes");
        const uMode = gl.getUniformLocation(program, "uMode");
        const uTime = gl.getUniformLocation(program, "uTime");
        const params = new URLSearchParams(location.search);
        const initialScene = params.get("scene");
        let mode = initialScene === "before" ? 0 : initialScene === "median" ? 2 : 1;
        const buttons = Array.from(document.querySelectorAll("[data-supersample-scene-mode]"));
        for (const btn of buttons) {
          const value = btn.dataset.supersampleSceneMode;
          const active = value === initialScene || (!initialScene && value === "average");
          btn.classList.toggle("active", active);
        }
        for (const btn of buttons) {
          btn.addEventListener("click", function () {
            const value = btn.dataset.supersampleSceneMode;
            mode = value === "before" ? 0 : value === "median" ? 2 : 1;
            for (const b of buttons) b.classList.toggle("active", b === btn);
          });
        }
        function draw(ms) {
          const w = sceneCanvas.width;
          const h = sceneCanvas.height;
          gl.viewport(0, 0, w, h);
          gl.uniform2f(uRes, w, h);
          gl.uniform1f(uMode, mode);
          gl.uniform1f(uTime, ms / 1000);
          gl.drawArrays(gl.TRIANGLES, 0, 3);
          requestAnimationFrame(draw);
        }
        requestAnimationFrame(draw);
        if (status) status.textContent = "WebGL2 scene ready: 16 samples per pixel.";
      } catch (err) {
        if (status) status.textContent = "WebGL2 scene failed: " + err.message;
      }
    }
  }

  // ---- 2. Recorded showcase image: before vs 16-texel average/median ----
  const imageBox = document.querySelector("[data-supersample-image]");
  if (imageBox) {
    const src = imageBox.dataset.src;
    const before = imageBox.querySelector("[data-supersample-before]");
    const after = imageBox.querySelector("[data-supersample-after]");
    const methodButtons = Array.from(imageBox.querySelectorAll("[data-supersample-method]"));
    const viewButtons = Array.from(imageBox.querySelectorAll("[data-supersample-view]"));
    const status = imageBox.querySelector("[data-supersample-status]");
    const params = new URLSearchParams(location.search);
    let method = params.get("method") === "median" ? "median" : "average";
    let pixels = null;
    let width = 0;
    let height = 0;
    let lowW = 0;
    let lowH = 0;
    function draw() {
      if (!pixels) return;
      const beforeCtx = before.getContext("2d");
      const afterCtx = after.getContext("2d");
      beforeCtx.imageSmoothingEnabled = false;
      afterCtx.imageSmoothingEnabled = false;
      const bImg = beforeCtx.createImageData(lowW, lowH);
      const aImg = afterCtx.createImageData(lowW, lowH);
      for (let y = 0; y < lowH; y++) {
        for (let x = 0; x < lowW; x++) {
          const sx = x * 4;
          const sy = y * 4;
          // Before: one nearest texel (the centre of the 4x4 block).
          const ci = ((sy + 2) * width + (sx + 2)) * 4;
          const bi = (y * lowW + x) * 4;
          bImg.data[bi] = pixels[ci];
          bImg.data[bi + 1] = pixels[ci + 1];
          bImg.data[bi + 2] = pixels[ci + 2];
          bImg.data[bi + 3] = 255;
          if (method === "average") {
            let r = 0, g = 0, b = 0;
            for (let dy = 0; dy < 4; dy++) {
              for (let dx = 0; dx < 4; dx++) {
                const i = ((sy + dy) * width + (sx + dx)) * 4;
                r += pixels[i]; g += pixels[i + 1]; b += pixels[i + 2];
              }
            }
            aImg.data[bi] = r / 16;
            aImg.data[bi + 1] = g / 16;
            aImg.data[bi + 2] = b / 16;
          } else {
            const rs = [], gs = [], bs = [];
            for (let dy = 0; dy < 4; dy++) {
              for (let dx = 0; dx < 4; dx++) {
                const i = ((sy + dy) * width + (sx + dx)) * 4;
                rs.push(pixels[i]); gs.push(pixels[i + 1]); bs.push(pixels[i + 2]);
              }
            }
            aImg.data[bi] = median16(rs);
            aImg.data[bi + 1] = median16(gs);
            aImg.data[bi + 2] = median16(bs);
          }
          aImg.data[bi + 3] = 255;
        }
      }
      beforeCtx.putImageData(bImg, 0, 0);
      afterCtx.putImageData(aImg, 0, 0);
    }
    const img = new Image();
    img.onload = function () {
      width = img.naturalWidth;
      height = img.naturalHeight;
      lowW = Math.max(1, Math.floor(width / 4));
      lowH = Math.max(1, Math.floor(height / 4));
      before.width = lowW; before.height = lowH;
      after.width = lowW; after.height = lowH;
      const source = document.createElement("canvas");
      source.width = width; source.height = height;
      const ctx = source.getContext("2d");
      ctx.drawImage(img, 0, 0);
      pixels = ctx.getImageData(0, 0, width, height).data;
      draw();
      if (status) status.textContent = "16-sample average/median downsampling ready.";
    };
    img.onerror = function () {
      if (status) status.textContent = "Recorded image could not be loaded.";
    };
    img.src = src;
    for (const btn of methodButtons) {
      btn.addEventListener("click", function () {
        method = btn.dataset.supersampleMethod;
        for (const b of methodButtons) b.classList.toggle("active", b === btn);
        draw();
      });
    }
    for (const btn of viewButtons) {
      btn.addEventListener("click", function () {
        const view = btn.dataset.supersampleView;
        imageBox.dataset.view = view;
        for (const b of viewButtons) b.classList.toggle("active", b === btn);
      });
    }
    imageBox.dataset.view = params.get("view") || "both";
    for (const b of methodButtons) b.classList.toggle("active", b.dataset.supersampleMethod === method);
    for (const b of viewButtons) b.classList.toggle("active", b.dataset.supersampleView === imageBox.dataset.view);
  }
})();

// PURPOSE: technique comparison grid. Renders the game-like WebGL2 scene at
// 16× linear resolution (16x16 pixels per final pixel) and samples the
// recorded showcase render at its full resolution, then builds labeled grid
// cells for progressive 16→8→4→2→1 averaging stages, random 16-texel sampling,
// 4x4 jittered average, 4x4 median, tent and Gaussian filters.
(function () {
  "use strict";

  function mulberry32(seed) {
    return function () {
      seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function down2x(src, w, h) {
    const nw = w >> 1, nh = h >> 1;
    const out = new Uint8ClampedArray(nw * nh * 4);
    for (let y = 0; y < nh; y++) {
      for (let x = 0; x < nw; x++) {
        const o = (y * nw + x) * 4;
        for (let c = 0; c < 3; c++) {
          const a = src[((y * 2) * w + (x * 2)) * 4 + c];
          const b = src[((y * 2) * w + (x * 2 + 1)) * 4 + c];
          const d = src[(((y * 2 + 1) * w + (x * 2)) * 4) + c];
          const e = src[(((y * 2 + 1) * w + (x * 2 + 1)) * 4) + c];
          out[o + c] = (a + b + d + e + 2) >> 2;
        }
        out[o + 3] = 255;
      }
    }
    return { data: out, w: nw, h: nh };
  }

  function sampleBlock(src, sw, W, H, kind) {
    const out = new Uint8ClampedArray(W * H * 4);
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const bx = x * 16, by = y * 16;
        const o = (y * W + x) * 4;
        let r = 0, g = 0, b = 0;
        if (kind === "before") {
          const i = ((by + 8) * sw + bx + 8) * 4;
          r = src[i]; g = src[i + 1]; b = src[i + 2];
        } else if (kind === "random16") {
          const rnd = mulberry32((x + 1) * 73856093 ^ (y + 1) * 19349663);
          for (let s = 0; s < 16; s++) {
            const dx = Math.floor(rnd() * 16), dy = Math.floor(rnd() * 16);
            const i = ((by + dy) * sw + bx + dx) * 4;
            r += src[i]; g += src[i + 1]; b += src[i + 2];
          }
          r /= 16; g /= 16; b /= 16;
        } else if (kind === "jitter4x4" || kind === "median4x4") {
          const rs = [], gs = [], bs = [];
          for (let j = 0; j < 4; j++) {
            for (let i = 0; i < 4; i++) {
              const px = bx + i * 4 + 2, py = by + j * 4 + 2;
              const idx = (py * sw + px) * 4;
              rs.push(src[idx]); gs.push(src[idx + 1]); bs.push(src[idx + 2]);
            }
          }
          if (kind === "jitter4x4") {
            r = rs.reduce(function (a, v) { return a + v; }, 0) / 16;
            g = gs.reduce(function (a, v) { return a + v; }, 0) / 16;
            b = bs.reduce(function (a, v) { return a + v; }, 0) / 16;
          } else {
            rs.sort(function (a, v) { return a - v; });
            gs.sort(function (a, v) { return a - v; });
            bs.sort(function (a, v) { return a - v; });
            r = (rs[7] + rs[8]) / 2; g = (gs[7] + gs[8]) / 2; b = (bs[7] + bs[8]) / 2;
          }
        } else {
          // tent or gaussian weights over the 16x16 high-resolution block.
          let wr = 0;
          for (let dy = 0; dy < 16; dy++) {
            for (let dx = 0; dx < 16; dx++) {
              const ox = dx - 7.5, oy = dy - 7.5;
              let wgt;
              if (kind === "tent") {
                wgt = (8 - Math.abs(ox)) * (8 - Math.abs(oy));
              } else {
                wgt = Math.exp(-(ox * ox + oy * oy) / (2 * 4 * 4));
              }
              const idx = ((by + dy) * sw + bx + dx) * 4;
              r += src[idx] * wgt; g += src[idx + 1] * wgt; b += src[idx + 2] * wgt;
              wr += wgt;
            }
          }
          r /= wr; g /= wr; b /= wr;
        }
        out[o] = r; out[o + 1] = g; out[o + 2] = b; out[o + 3] = 255;
      }
    }
    return { data: out, w: W, h: H };
  }

  function pixelsToCanvas(data, w, h, displayW, displayH) {
    const tmp = document.createElement("canvas");
    tmp.width = w; tmp.height = h;
    const tctx = tmp.getContext("2d");
    const img = tctx.createImageData(w, h);
    img.data.set(data);
    tctx.putImageData(img, 0, 0);
    const out = document.createElement("canvas");
    out.width = displayW; out.height = displayH;
    const octx = out.getContext("2d");
    octx.imageSmoothingEnabled = false;
    octx.drawImage(tmp, 0, 0, displayW, displayH);
    return out;
  }

  function buildGrid(container, cells, note) {
    container.replaceChildren();
    for (const cell of cells) {
      const fig = document.createElement("figure");
      fig.className = "ss-cell";
      fig.appendChild(cell.canvas);
      const cap = document.createElement("figcaption");
      cap.textContent = cell.label;
      fig.appendChild(cap);
      const d = cell.canvas.getContext("2d").getImageData(0, 0, cell.canvas.width, cell.canvas.height).data;
      let hash = 2166136261;
      for (let i = 0; i < d.length; i += 7) { hash ^= d[i]; hash = Math.imul(hash, 16777619); }
      fig.dataset.checksum = (hash >>> 0).toString(16);
      container.appendChild(fig);
    }
    if (note) note.textContent = cells.length + " technique cells rendered.";
  }

  function makeTechniqueCells(src, sw, sh, W, H) {
    const displayW = 320, displayH = Math.round(displayW * H / W);
    const cells = [];
    const before = sampleBlock(src, sw, W, H, "before");
    cells.push({
      label: "Before: 1 sample (" + W + "×" + H + ")",
      canvas: pixelsToCanvas(before.data, before.w, before.h, displayW, displayH),
    });
    // Progressive chain 16 -> 8 -> 4 -> 2 -> 1, averaging 2x2 at each stage.
    const stage16 = { data: src, w: sw, h: sh };
    const stage8 = down2x(stage16.data, sw, sh);
    const stage4 = down2x(stage8.data, stage8.w, stage8.h);
    const stage2 = down2x(stage4.data, stage4.w, stage4.h);
    const stage1 = down2x(stage2.data, stage2.w, stage2.h);
    const stageCells = [
      ["Progressive 16→8→4→2→1: stage 16", stage16, "16×"],
      ["Progressive stage 8 (2x2 average)", stage8, "8×"],
      ["Progressive stage 4 (2x2 average)", stage4, "4×"],
      ["Progressive stage 2 (2x2 average)", stage2, "2×"],
      ["Progressive stage 1 (final 2x2 average)", stage1, "1×"],
    ];
    for (const [label, res, scale] of stageCells) {
      const c = pixelsToCanvas(res.data, res.w, res.h, displayW, displayH);
      cells.push({ label: label + " " + res.w + "×" + res.h + " (" + scale + " linear)", canvas: c });
    }
    const techs = [
      ["Random 16 texels", "random16"],
      ["4×4 jittered average (16 samples)", "jitter4x4"],
      ["4×4 median (16 samples)", "median4x4"],
      ["Tent filter (16×16 weights)", "tent"],
      ["Gaussian filter (16×16 weights)", "gaussian"],
    ];
    for (const [label, kind] of techs) {
      const res = sampleBlock(src, sw, W, H, kind);
      cells.push({ label: label + " (" + W + "×" + H + ")", canvas: pixelsToCanvas(res.data, res.w, res.h, displayW, displayH) });
    }
    return cells;
  }

  // Live game-like scene: render at 16× linear resolution into an offscreen
  // framebuffer, read pixels, then build the technique grid.
  const sceneGrid = document.querySelector("[data-supersample-grid-scene]");
  if (sceneGrid) {
    const W = Number(sceneGrid.dataset.targetW || 80);
    const H = Number(sceneGrid.dataset.targetH || 45);
    const SW = W * 16, SH = H * 16;
    const status = document.querySelector("[data-supersample-grid-scene-status]");
    const canvas = document.createElement("canvas");
    canvas.width = SW; canvas.height = SH;
    const gl = canvas.getContext("webgl2", { antialias: false, preserveDrawingBuffer: true });
    if (!gl) {
      if (status) status.textContent = "WebGL2 is not available for the 16× scene render.";
    } else {
      const vs = `#version 300 es
      in vec2 aPos; out vec2 vUv;
      void main(){ vUv = aPos*0.5+0.5; gl_Position = vec4(aPos,0.0,1.0); }`;
      const fs = `#version 300 es
      precision highp float;
      in vec2 vUv;
      out vec4 outColor;
      uniform vec2 uRes;
      const vec3 CENTERS[9] = vec3[9](
        vec3(-2.4,0.9,0.0), vec3(-0.6,1.2,0.6), vec3(1.2,0.8,-0.4),
        vec3(2.8,1.4,0.8), vec3(-1.6,0.6,-1.8), vec3(0.2,1.0,-2.2),
        vec3(1.8,0.7,2.0), vec3(-3.0,0.7,2.2), vec3(3.2,0.9,-1.8));
      const vec3 SIZES[9] = vec3[9](
        vec3(0.6,0.9,0.6), vec3(0.5,1.2,0.5), vec3(0.7,0.8,0.7),
        vec3(0.6,1.4,0.6), vec3(0.5,0.6,0.5), vec3(0.6,1.0,0.6),
        vec3(0.5,0.7,0.5), vec3(0.6,0.7,0.6), vec3(0.5,0.9,0.5));
      bool hitBox(vec3 ro, vec3 rd, vec3 c, vec3 s, out float t, out vec3 n){
        vec3 inv = 1.0 / rd;
        vec3 t0 = (c - s - ro) * inv;
        vec3 t1 = (c + s - ro) * inv;
        vec3 tmin = min(t0, t1);
        vec3 tmax = max(t0, t1);
        float tn = max(max(tmin.x, tmin.y), tmin.z);
        float tf = min(min(tmax.x, tmax.y), tmax.z);
        if (tf < max(tn, 0.0)) return false;
        t = tn > 0.0 ? tn : tf;
        if (t <= 0.0) return false;
        vec3 p = ro + rd * t - c;
        vec3 a = abs(p) / s;
        if (a.x >= a.y && a.x >= a.z) n = vec3(sign(p.x), 0.0, 0.0);
        else if (a.y >= a.z) n = vec3(0.0, sign(p.y), 0.0);
        else n = vec3(0.0, 0.0, sign(p.z));
        return true;
      }
      vec3 scene(vec2 uv){
        vec2 p = uv * 2.0 - 1.0;
        p.x *= uRes.x / uRes.y;
        float ang = 0.35;
        vec3 ro = vec3(sin(ang) * 7.5, 3.4, cos(ang) * 7.5);
        vec3 target = vec3(0.0, 1.0, 0.0);
        vec3 f = normalize(target - ro);
        vec3 r = normalize(cross(f, vec3(0.0, 1.0, 0.0)));
        vec3 u = cross(r, f);
        vec3 rd = normalize(p.x * r + p.y * u + 1.7 * f);
        vec3 sunDir = normalize(vec3(0.4, 0.8, 0.3));
        vec3 sky = mix(vec3(0.03, 0.06, 0.10), vec3(0.28, 0.42, 0.52), clamp(rd.y * 1.4 + 0.15, 0.0, 1.0));
        sky += vec3(0.9, 0.75, 0.45) * pow(max(dot(rd, sunDir), 0.0), 180.0);
        float bestT = 1e6;
        vec3 col = sky;
        if (rd.y < -0.001) {
          float tg = -ro.y / rd.y;
          if (tg > 0.0 && tg < bestT) {
            bestT = tg;
            vec3 gp = ro + rd * tg;
            float grid = 0.5 + 0.5 * step(0.5, fract(gp.x) + fract(gp.z));
            col = mix(vec3(0.10, 0.16, 0.13), vec3(0.14, 0.22, 0.17), grid);
          }
        }
        for (int i = 0; i < 9; i++) {
          float tb; vec3 nb;
          if (hitBox(ro, rd, CENTERS[i], SIZES[i], tb, nb) && tb < bestT) {
            bestT = tb;
            float light = 0.35 + 0.65 * max(dot(nb, sunDir), 0.0);
            vec3 base = mix(vec3(0.75, 0.42, 0.26), vec3(0.30, 0.72, 0.68), fract(float(i) * 0.37));
            col = base * light;
          }
        }
        return col;
      }
      void main(){
        vec3 col = scene(vUv);
        col = pow(clamp(col, 0.0, 1.0), vec3(0.4545));
        outColor = vec4(col, 1.0);
      }`;
      function sh(type, source) {
        const s = gl.createShader(type); gl.shaderSource(s, source); gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) || "shader compile error");
        return s;
      }
      try {
        const prog = gl.createProgram();
        gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs));
        gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fs));
        gl.linkProgram(prog);
        if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog) || "program link error");
        gl.useProgram(prog);
        const buf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, buf);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
        const loc = gl.getAttribLocation(prog, "aPos");
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
        gl.uniform2f(gl.getUniformLocation(prog, "uRes"), SW, SH);
        gl.viewport(0, 0, SW, SH);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        const raw = new Uint8Array(SW * SH * 4);
        gl.readPixels(0, 0, SW, SH, gl.RGBA, gl.UNSIGNED_BYTE, raw);
        // Flip Y so the image is upright.
        const flipped = new Uint8ClampedArray(SW * SH * 4);
        for (let y = 0; y < SH; y++) {
          const srcRow = (SH - 1 - y) * SW * 4;
          flipped.set(raw.subarray(srcRow, srcRow + SW * 4), y * SW * 4);
        }
        const cells = makeTechniqueCells(flipped, SW, SH, W, H);
        buildGrid(sceneGrid, cells, status);
      } catch (err) {
        if (status) status.textContent = "16× scene render failed: " + err.message;
      }
    }
  }

  // Recorded showcase render: sample its full-resolution pixels at 16× lower
  // target resolution (1280x720 -> 80x45) and build the same technique grid.
  const imageGrid = document.querySelector("[data-supersample-grid-image]");
  if (imageGrid) {
    const status = document.querySelector("[data-supersample-grid-image-status]");
    const img = new Image();
    img.onload = function () {
      const W = Math.floor(img.naturalWidth / 16);
      const H = Math.floor(img.naturalHeight / 16);
      const sw = W * 16, sh = H * 16;
      const srcCanvas = document.createElement("canvas");
      srcCanvas.width = sw; srcCanvas.height = sh;
      const ctx = srcCanvas.getContext("2d");
      ctx.drawImage(img, 0, 0, sw, sh);
      const pixels = ctx.getImageData(0, 0, sw, sh).data;
      const cells = makeTechniqueCells(pixels, sw, sh, W, H);
      buildGrid(imageGrid, cells, status);
    };
    img.onerror = function () {
      if (status) status.textContent = "Recorded showcase image could not be loaded.";
    };
    img.src = imageGrid.dataset.src;
  }
})();
