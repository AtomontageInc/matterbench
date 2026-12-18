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
