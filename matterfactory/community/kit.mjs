// Only the approved root ZIP and bounded, typed settings are inputs to a remix.
// User-supplied scripts, paths and Lua expressions never enter the builder.
import {strFromU8, strToU8, unzipSync, zipSync} from "fflate";

export class Problem extends Error {
  constructor(status, text) {
    super(text);
    this.status = status;
  }
}
export function check(value, error, status = 400) {
  if (!value) throw new Problem(status, error);
}
export function text(value, max, multiline = false) {
  check(typeof value === "string" && value.trim() && value.length <= max &&
    !/[\u0000-\u0009\u000b-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(value) &&
    (multiline || !value.includes("\n")), "Enter plain text, up to " + max + " characters.");
  return value.trim();
}
export async function hash(bytes) {
  const data = typeof bytes === "string" ? strToU8(bytes) : bytes;
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
  return Array.from(digest, x => x.toString(16).padStart(2, "0")).join("");
}

export function inspect(blob, original) {
  const files = unzipSync(blob);
  const meta = JSON.parse(strFromU8(files["recipe.json"]));
  check(meta.id === original.id && meta.entry === original.entry, "Wrong release.", 503);
  const settings = {}, allowed = {};
  if (meta.kind === "study") {
    Object.assign(settings, meta.settings);
    Object.assign(allowed, meta.allowed);
  } else {
    const design = JSON.parse(strFromU8(files["design.json"]));
    settings.rate = design.rate;
    allowed.rate = {type:"number", min:design.mode === "index" ? 0.5 : 0.1, max:design.mode === "index" ? 2 : 10};
    const palette = new Map();
    for (const part of design.parts) {
      for (const brush of part.brushes) {
        const color = brush[2];
        if (typeof color !== "string" || !/^[0-9a-f]{6}$/i.test(color)) continue;
        palette.set(color, 1 + (palette.get(color) || 0));
      }
    }
    const colors = [...palette].sort((a,b) => b[1] - a[1]).slice(0,8);
    for (const [color] of colors) {
      settings["color_" + color] = color;
      allowed["color_" + color] = {type:"hex6"};
    }
  }
  return {files, meta, settings, allowed};
}

export function normalized(values, kit) {
  check(values && typeof values === "object" && !Array.isArray(values) &&
    Object.keys(values).length === Object.keys(kit.settings).length, "Supply the full set of recipe settings.");
  const clean = {};
  for (const key of Object.keys(kit.settings)) {
    const value = values[key], rule = kit.allowed[key];
    check(rule && Object.hasOwn(values, key), "Missing setting " + key);
    if (rule.choices) check(rule.choices.includes(value), "Unsupported choice for " + key);
    else if (rule.type === "hex6") {
      check(typeof value === "string" && /^[0-9a-f]{6}$/i.test(value), "Enter a six-digit colour for " + key);
    } else {
      check(["integer","number"].includes(rule.type) && typeof value === "number" &&
        Number.isFinite(value) && value >= rule.min && value <= rule.max &&
        (rule.type !== "integer" || Number.isSafeInteger(value)), "Outside the allowed range for " + key);
    }
    clean[key] = value;
  }
  return clean;
}

export function changes(previous, next) {
  const fields = ["name","description","mode","price"];
  const diff = [];
  for (const key of fields) {
    if (previous[key] !== next[key]) diff.push({key, before:previous[key], after:next[key]});
  }
  for (const [key, value] of Object.entries(next.settings)) {
    if (previous.settings[key] !== value) diff.push({key:"settings." + key,before:previous.settings[key],after:value});
  }
  return diff;
}

const jsonFile = obj => strToU8(JSON.stringify(obj,null,2) + "\n");
function replaceOnce(source, pattern, replacement) {
  let matches = 0;
  const result = source.replace(pattern, (...args) => { matches++; return replacement(...args); });
  check(matches === 1, "This recipe needs a different builder.", 409);
  return result;
}

export async function filesFor(kit, version, original) {
  const files = {...kit.files};
  const meta = {...kit.meta};
  const values = normalized(version.settings, kit);
  let source = strFromU8(files[meta.entry]);
  if (meta.kind === "study") {
    const fields = Object.keys(values).map(k => "    " + k + "=" + JSON.stringify(values[k]) + ",");
    source = replaceOnce(source, /^local EDITION=\{[\s\S]*?^\}/gm,
      () => "local EDITION={\n" + fields.join("\n") + "\n}");
    meta.settings = values;
    // A changed layout needs a new measurement in the engine.
    meta.originalMeasurements = true;
  } else {
    const design = JSON.parse(strFromU8(files["design.json"]));
    const color = x => values["color_" + x] || x;
    design.name = version.name;
    design.story = version.description;
    design.rate = values.rate;
    for (const p of design.parts) {
      for (const b of p.brushes) b[2] = color(b[2]);
    }
    source = replaceOnce(source,/^    rate = [0-9.e+-]+,/gm,() => "    rate = " + values.rate + ",");
    source = source.replace(/(\{"[a-zA-Z0-9_]+", "[a-zA-Z0-9_]+", ")([a-f0-9]{6})(")/gi,
      (_,prefix,hex,end) => prefix + color(hex) + end);
    files["design.json"] = jsonFile(design);
    meta.originalDesignSha256 = meta.designSha256;
    delete meta.designSha256;
    meta.designFileSha256 = await hash(files["design.json"]);
  }
  files[meta.entry] = strToU8(source);
  const credit = {
    id: version.id, name: version.name, maker: version.maker, publisher: version.publisher,
    revision: version.rev, parent: version.parent, parentRevision: version.parentRev,
    root: original.id, rootSha256: original.sha256, createdAt:version.at,
    sourceCommit:original.git?.head, author: original.maker, terms:version.mode, credits:version.price,
    parentMaker:version.parentMaker, parentName:version.parentName
  };
  Object.assign(meta,{id:version.id,name:version.name,description:version.description,remix:credit});
  files["recipe.json"] = jsonFile(meta);
  files["Remix.json"] = jsonFile(credit);
  files["README.md"] = strToU8("MatterLibrary remix #" + version.id + " by @" + version.maker +
    "\n\nBased on #" + version.parent + " v" + version.parentRev + (version.parentMaker ? " by @" + version.parentMaker : "") +
    ". The original setup guide follows. This edition needs a fresh bake. " +
    "Measurements, previews and play checks refer to the original. Import one version at a time.\n\n" +
    strFromU8(files["README.md"]));
  return files;
}

export async function build(kit,version,original) {
  const files=await filesFor(kit,version,original);
  // Stable ZIP timestamps keep the same immutable revision byte-identical.
  return zipSync(files, {level: 4, mtime: new Date("2000-01-01T00:00:00Z")});
}
