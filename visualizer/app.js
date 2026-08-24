const $ = (q) => document.querySelector(q);
const canvas = $('#world');
const ctx = canvas.getContext('2d', { alpha: false });
const params = new URLSearchParams(location.search);
let song = params.get('song') || 'abab';
const requestedTime = Number(params.get('t') || '0');
let paused = params.get('paused') !== '0';
const debugEnabled = params.get('debug') === '1';
const uiVisible = params.get('ui') !== '0';
const grayscale = params.get('grayscale') === '1';
const quality = ['high', 'ultra'].includes(params.get('quality')) ? params.get('quality') : 'accept';
const q = quality === 'ultra'
  ? { dpr: Math.min(devicePixelRatio, 2), dust: 1050, orbitSteps: 150 }
  : quality === 'high'
    ? { dpr: Math.min(devicePixelRatio, 1.5), dust: 700, orbitSteps: 120 }
    : { dpr: 1, dust: 320, orbitSteps: 84 };

if (!uiVisible) document.querySelectorAll('.controls,.sections,.title-lockup,.status').forEach(el => el.classList.add('hidden'));
if (debugEnabled) $('#debug').classList.remove('hidden');

let plan, fixtures, currentItem, media = null, stars = [], system = null, reactivityTimeline = null, configurationTimeline = null;
let time = 0, last = performance.now(), mode = 'director';
let exploreYaw = 0.72, explorePitch = 0.28, exploreDistance = 78, dragging = false, lastPointer = null;
let liveState = {};

class Rng {
  constructor(text) {
    let h = 2166136261;
    for (const ch of text) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
    this.s = h >>> 0 || 1;
  }
  next() { this.s ^= this.s << 13; this.s ^= this.s >>> 17; this.s ^= this.s << 5; return (this.s >>> 0) / 4294967296; }
  range(a, b) { return a + (b - a) * this.next(); }
}

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const V = (x = 0, y = 0, z = 0) => ({ x, y, z });
const add = (a, b) => V(a.x + b.x, a.y + b.y, a.z + b.z);
const sub = (a, b) => V(a.x - b.x, a.y - b.y, a.z - b.z);
const mul = (a, s) => V(a.x * s, a.y * s, a.z * s);
const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
const cross = (a, b) => V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
const len = (a) => Math.hypot(a.x, a.y, a.z) || 1;
const norm = (a) => mul(a, 1 / len(a));
function rotX(p, a) { const c = Math.cos(a), s = Math.sin(a); return V(p.x, p.y * c - p.z * s, p.y * s + p.z * c); }
function rotY(p, a) { const c = Math.cos(a), s = Math.sin(a); return V(p.x * c + p.z * s, p.y, -p.x * s + p.z * c); }
function rotZ(p, a) { const c = Math.cos(a), s = Math.sin(a); return V(p.x * c - p.y * s, p.x * s + p.y * c, p.z); }
function rotate(p, x = 0, y = 0, z = 0) { return rotZ(rotY(rotX(p, x), y), z); }

function buildReactivityTimeline() {
  const source = plan.curves.samples;
  if (!source.length) { reactivityTimeline = []; return; }
  const keys = ['energy', 'bass', 'brightness', 'width', 'percussiveness', 'harmonicity', 'spectral_motion', 'onset', 'pan'];
  const radius = { short: 4, medium: 14, long: 32 };
  const averaged = (i, r, key) => {
    let sum = 0, weight = 0;
    const lo = Math.max(0, i - r), hi = Math.min(source.length - 1, i + r);
    for (let j = lo; j <= hi; j++) {
      const d = Math.abs(j - i) / Math.max(1, r);
      const w = 1 - 0.72 * d;
      sum += (source[j][key] || 0) * w; weight += w;
    }
    return weight ? sum / weight : 0;
  };
  reactivityTimeline = source.map((sample, i) => {
    const item = { t: sample.t };
    for (const key of keys) {
      item[key + 'Short'] = averaged(i, radius.short, key);
      item[key] = averaged(i, radius.medium, key);
      item[key + 'Long'] = averaged(i, radius.long, key);
    }
    return item;
  });

  // Give every musical dimension a useful visual range without changing the
  // underlying telemetry. Raw brightness/motion values are often an order of
  // magnitude smaller than bass/energy, so direct 0..1 mapping makes them
  // visually disappear. Robust per-song p05/p95 normalization preserves the
  // song's internal contrast while ignoring isolated spikes.
  const percentile = (values, q) => {
    const sorted = [...values].sort((a, b) => a - b);
    const pos = clamp(q) * Math.max(0, sorted.length - 1);
    const lo = Math.floor(pos), hi = Math.min(sorted.length - 1, lo + 1), f = pos - lo;
    return lerp(sorted[lo] || 0, sorted[hi] || 0, f);
  };
  const normalKeys = ['energy', 'bass', 'brightness', 'width', 'percussiveness', 'harmonicity', 'spectral_motion', 'onset'];
  for (const key of normalKeys) {
    const values = reactivityTimeline.map(x => x[key]);
    const lo = percentile(values, 0.05), hi = percentile(values, 0.95), span = Math.max(1e-5, hi - lo);
    for (const item of reactivityTimeline) {
      const relative = clamp((item[key] - lo) / span);
      // Energy/bass already have meaningful absolute scale; preserve some of it.
      const absoluteWeight = (key === 'energy' || key === 'bass') ? 0.28 : 0.08;
      item[key + 'N'] = clamp(relative * (1 - absoluteWeight) + clamp(item[key]) * absoluteWeight);
    }
  }
  const pan95 = Math.max(0.03, percentile(reactivityTimeline.map(x => Math.abs(x.pan)), 0.95));
  for (const item of reactivityTimeline) item.panN = clamp(item.pan / pan95, -1, 1);

  let clock = 0;
  reactivityTimeline[0].motionClock = 0;
  for (let i = 1; i < reactivityTimeline.length; i++) {
    const a = reactivityTimeline[i - 1], b = reactivityTimeline[i];
    const dt = Math.max(0, b.t - a.t);
    const speedA = 0.72 + 0.42 * a.energyN + 0.18 * a.percussivenessN;
    const speedB = 0.72 + 0.42 * b.energyN + 0.18 * b.percussivenessN;
    clock += dt * (speedA + speedB) * 0.5;
    b.motionClock = clock;
  }
}
function reactivityAt(t) {
  const s = reactivityTimeline;
  if (!s || !s.length) return { energy: 0, bass: 0, brightness: 0, width: 0, percussiveness: 0, harmonicity: 0, spectral_motion: 0, onset: 0, energyN: 0, bassN: 0, brightnessN: 0, widthN: 0, percussivenessN: 0, harmonicityN: 0, spectral_motionN: 0, onsetN: 0, panN: 0, pan: 0, motionClock: t };
  if (t <= s[0].t) return s[0];
  if (t >= s.at(-1).t) {
    const last = { ...s.at(-1) };
    last.motionClock += t - last.t;
    return last;
  }
  let lo = 0, hi = s.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (s[m].t <= t) lo = m; else hi = m; }
  const a = s[lo], b = s[hi], f = clamp((t - a.t) / Math.max(1e-6, b.t - a.t));
  const out = {};
  for (const key of Object.keys(a)) out[key] = key === 't' ? t : (typeof a[key] === 'number' ? lerp(a[key], b[key], f) : a[key]);
  return out;
}

function sectionAt(t) { return plan.sections.find(s => t >= s.start && t < s.end) || plan.sections.at(-1) || null; }
function eventPulse(events, t, decay) {
  let p = 0;
  for (let i = events.length - 1; i >= 0; i--) {
    const dt = t - events[i].time;
    if (dt < 0) continue;
    if (dt > decay * 5) break;
    p = Math.max(p, events[i].strength * Math.exp(-dt / decay));
  }
  return p;
}

function motifConfig(id) {
  const m = plan.motifs[id] || plan.motifs[Object.keys(plan.motifs)[0]];
  return {
    orbitScale: clamp(0.96 + (m.base_spread - 1.0) * 0.07, 0.92, 1.08),
    planeTilt: clamp(m.plane_tilt * 0.26, -0.18, 0.18),
    inclinationScale: clamp(0.82 + m.fragility * 0.28, 0.80, 1.12),
    eccentricity: clamp(0.022 + m.fragility * 0.055, 0.02, 0.09),
    starScale: clamp(0.96 + m.massiveness * 0.10, 0.96, 1.06),
    ringStrength: clamp(0.14 + m.fragility * 0.22, 0.14, 0.34),
    articulation: m.articulation,
  };
}
function buildConfigurationTimeline() {
  const source = plan.curves.samples;
  if (!source.length) { configurationTimeline = []; return; }
  const keys = ['orbitScale', 'planeTilt', 'inclinationScale', 'eccentricity', 'starScale', 'ringStrength', 'articulation'];
  const raw = source.map(sample => {
    const sec = sectionAt(sample.t);
    const cfg = motifConfig(sec?.motif_id || 'FREE');
    return { t: sample.t, ...cfg };
  });
  const radius = Math.max(18, Math.min(70, Math.round((plan.metadata.duration > 60 ? 5.5 : 2.5) * plan.curves.hz)));
  configurationTimeline = raw.map((sample, i) => {
    const out = { t: sample.t };
    const lo = Math.max(0, i - radius), hi = Math.min(raw.length - 1, i + radius);
    for (const key of keys) {
      let sum = 0, weight = 0;
      for (let j = lo; j <= hi; j++) {
        const d = Math.abs(j - i) / Math.max(1, radius);
        const w = (1 - d) ** 2;
        sum += raw[j][key] * w; weight += w;
      }
      out[key] = weight ? sum / weight : sample[key];
    }
    return out;
  });
}
function configurationAt(t) {
  const s = configurationTimeline;
  if (!s || !s.length) return motifConfig(plan.sections.length ? (sectionAt(t)?.motif_id || plan.sections[0].motif_id) : 'FREE');
  if (t <= s[0].t) return s[0];
  if (t >= s.at(-1).t) return s.at(-1);
  let lo = 0, hi = s.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (s[m].t <= t) lo = m; else hi = m; }
  const a = s[lo], b = s[hi], f = clamp((t - a.t) / Math.max(1e-6, b.t - a.t));
  const out = {};
  for (const key of Object.keys(a)) if (key !== 't') out[key] = lerp(a[key], b[key], f);
  return out;
}

function spectacleAt(t) {
  let best = { anticipation: 0, tension: 0, release: 0, strength: 0, event: null, index: -1 };
  plan.events.transitions.forEach((event, index) => {
    const dt = t - event.time;
    const strong = event.kind === 'collapse-release' ? 1 : 0.48;
    const strength = event.novelty * strong;
    let anticipation = 0, tension = 0, release = 0;
    if (dt >= -8 && dt < 0) anticipation = smooth((dt + 8) / 8) * strength;
    if (dt >= -8 && dt < 0) tension = anticipation;
    if (dt >= 0 && dt < 4) tension = Math.exp(-dt / 0.9) * strength;
    if (dt >= 0 && dt < 6.5) release = (1 - Math.exp(-dt / 0.55)) * Math.exp(-dt / 2.6) * strength;
    const score = Math.max(anticipation, tension, release);
    if (score > Math.max(best.anticipation, best.tension, best.release)) best = { anticipation, tension, release, strength, event, index };
  });
  return best;
}

function buildSystem() {
  const rng = new Rng(plan.metadata.deterministic_seed + ':persistent-system');
  const frag = plan.global.fragility, mass = plan.global.massiveness, dyn = plan.global.dynamic_range;
  const count = plan.global.silence ? 1 : Math.max(4, Math.min(6, Math.round(4 + frag * 1.25 + dyn * 0.9)));
  const starRadius = 4.7 + mass * 3.2;
  const planets = [];
  for (let i = 0; i < count; i++) {
    const outer = i / Math.max(1, count - 1);
    planets.push({
      id: `planet-${i + 1}`,
      radius: Math.max(0.65, (1.65 - outer * 0.52) * rng.range(0.78, 1.18) + mass * 0.35),
      orbit: 13 + i * (7.4 + mass * 1.2) + rng.range(-0.8, 0.8),
      phase: rng.range(0, Math.PI * 2),
      rate: (0.042 + i * 0.0105) * (i % 2 ? 1 : -1) * rng.range(0.88, 1.12),
      inclination: rng.range(-0.34, 0.34),
      eccentricity: rng.range(0.015, 0.07),
      ringed: i > 0 && rng.next() > 0.68,
      shade: rng.range(0.72, 1.0),
    });
  }
  const outerOrbit = planets.length ? planets.at(-1).orbit : 35;
  const debris = [];
  for (let i = 0; i < 110; i++) {
    debris.push({
      phase: rng.range(0, Math.PI * 2),
      orbit: outerOrbit * rng.range(1.08, 1.42),
      rate: rng.range(0.012, 0.031) * (rng.next() > 0.28 ? 1 : -1),
      inclination: rng.range(-0.18, 0.18),
      size: rng.range(0.24, 0.85),
      alpha: rng.range(0.30, 1.0),
    });
  }
  return { starRadius, planets, debris };
}

function dynamicState(t) {
  const music = reactivityAt(t), cfg = configurationAt(t), spectacle = spectacleAt(t);
  const energy = music.energyN ?? music.energy, bass = music.bassN ?? music.bass;
  const bright = music.brightnessN ?? music.brightness, width = music.widthN ?? music.width;
  const perc = music.percussivenessN ?? music.percussiveness, harmonic = music.harmonicityN ?? music.harmonicity;
  const motion = music.spectral_motionN ?? music.spectral_motion, onset = music.onsetN ?? music.onset;
  const pressure = clamp(0.44 * energy + 0.28 * bass + 0.28 * perc);
  const beat = Math.max(eventPulse(plan.events.beats, t, 0.24), eventPulse(plan.events.onsets, t, 0.13) * 0.24);

  // These are deliberately large enough to read from across the room, but all
  // are driven by multi-second smoothed signals so bodies never twitch.
  const orbitCompression = 1 - 0.20 * energy - 0.07 * bass - 0.07 * spectacle.tension + 0.10 * spectacle.release;
  const orbitBreath = 0.96 + 0.16 * width + 0.08 * bright;
  const planeAlignment = clamp((0.48 + 0.92 * width + 0.30 * (1 - harmonic)) * (1 - spectacle.tension * 0.42), 0.34, 1.55);
  const glow = clamp(0.16 + 0.42 * energy + 0.26 * bright + 0.16 * motion);
  const field = { energy, bass, bright, width, perc, harmonic, motion, onset, pan: music.panN ?? music.pan };
  return { music, field, cfg, spectacle, pressure, beat, orbitCompression, orbitBreath, planeAlignment, glow };
}

function planetPosition(planet, index, t, ds) {
  const angle = planet.phase + planet.rate * ds.music.motionClock;
  const r = planet.orbit * ds.cfg.orbitScale * ds.orbitCompression * ds.orbitBreath;
  const ecc = clamp(planet.eccentricity + ds.cfg.eccentricity * 0.28 + ds.field.bright * 0.11 + ds.field.motion * 0.045, 0.015, 0.24);
  const warp = ds.field.motion * (0.5 + index * 0.13);
  let p = V(Math.cos(angle) * r * (1 + ecc), Math.sin(angle * 2 + planet.phase) * warp, Math.sin(angle) * r * (1 - ecc));
  const inc = planet.inclination * ds.cfg.inclinationScale * ds.planeAlignment;
  p = rotate(p, inc, ds.field.pan * 0.08, ds.cfg.planeTilt * (0.55 + ds.field.width * 0.55));
  return p;
}
function orbitPoint(planet, index, a, ds) {
  const r = planet.orbit * ds.cfg.orbitScale * ds.orbitCompression * ds.orbitBreath;
  const ecc = clamp(planet.eccentricity + ds.cfg.eccentricity * 0.28 + ds.field.bright * 0.11 + ds.field.motion * 0.045, 0.015, 0.24);
  const warp = ds.field.motion * (0.5 + index * 0.13);
  let p = V(Math.cos(a) * r * (1 + ecc), Math.sin(a * 2 + planet.phase) * warp, Math.sin(a) * r * (1 - ecc));
  const inc = planet.inclination * ds.cfg.inclinationScale * ds.planeAlignment;
  return rotate(p, inc, ds.field.pan * 0.08, ds.cfg.planeTilt * (0.55 + ds.field.width * 0.55));
}

function cameraAt(t, ds, followPoint = null) {
  if (mode === 'follow' && followPoint) return { pos: add(followPoint, V(13, 7, 19)), target: followPoint, fov: 42 };
  if (mode === 'explore') {
    const cp = Math.cos(explorePitch), sp = Math.sin(explorePitch), cy = Math.cos(exploreYaw), sy = Math.sin(exploreYaw);
    return { pos: V(exploreDistance * cp * cy, exploreDistance * sp, exploreDistance * cp * sy), target: V(0, 0, 0), fov: 45 };
  }
  const progress = t / plan.metadata.duration;
  const finalPull = progress > 0.975 ? smooth((progress - 0.975) / 0.025) : 0;
  const angle = 0.78 + t * 0.0038;
  const distance = 80 + finalPull * 10;
  const height = 24 + finalPull * 5;
  return {
    pos: V(Math.cos(angle) * distance, height, Math.sin(angle) * distance),
    target: V(0, 0, 0),
    fov: 44 + finalPull,
  };
}
function makeProjector(cam) {
  const forward = norm(sub(cam.target, cam.pos)), right = norm(cross(forward, V(0, 1, 0))), up = norm(cross(right, forward));
  const f = 1 / Math.tan(cam.fov * Math.PI / 360), aspect = canvas.clientWidth / canvas.clientHeight;
  return (p) => {
    const rel = sub(p, cam.pos), z = dot(rel, forward);
    if (z <= 0.1) return null;
    const x = dot(rel, right), y = dot(rel, up), ndcX = (x / z) * f / aspect, ndcY = (y / z) * f;
    return { x: (ndcX * 0.5 + 0.5) * canvas.clientWidth, y: (-0.5 * ndcY + 0.5) * canvas.clientHeight, z, scale: (canvas.clientHeight * 0.5 * f) / z };
  };
}

function rgba(rgb, a) {
  if (grayscale) { const g = Math.round(rgb[0] * 0.3 + rgb[1] * 0.59 + rgb[2] * 0.11); return `rgba(${g},${g},${g},${a})`; }
  return `rgba(${Math.round(rgb[0])},${Math.round(rgb[1])},${Math.round(rgb[2])},${a})`;
}
function mixRGB(a, b, t) { t = clamp(t); return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)]; }
function scaleRGB(a, scale) { return [clamp(a[0] * scale, 0, 255), clamp(a[1] * scale, 0, 255), clamp(a[2] * scale, 0, 255)]; }
const pale = [202, 215, 255], violet = [181, 166, 246], blue = [103, 137, 213], white = [241, 244, 255];
const warm = [255, 166, 78], deepWarm = [205, 74, 48], cool = [144, 202, 255], cyan = [105, 220, 225];
const planetPalette = [[92, 135, 215], [202, 119, 85], [139, 112, 205], [92, 177, 170], [188, 154, 91], [101, 151, 190]];
function colorDrive(ds) { return clamp(0.04 + 0.52 * ds.field.bright + 0.34 * ds.field.width + 0.28 * (1 - ds.field.bass) + 0.18 * ds.field.motion); }
function starColor(ds) {
  const spectral = colorDrive(ds);
  return mixRGB(mixRGB(deepWarm, warm, 0.56 + ds.field.energy * 0.34), cool, spectral);
}
function orbitColor(ds, index) {
  const base = planetPalette[index % planetPalette.length];
  const spectral = colorDrive(ds);
  const luminous = mixRGB(base, spectral > 0.48 ? cyan : warm, 0.12 + spectral * 0.42);
  return mixRGB(luminous, white, ds.field.energy * 0.12);
}

function drawAmbient(ds) {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const tint = mixRGB([10, 7, 14], [6, 15, 27], ds.field.bright);
  const activeTint = mixRGB(tint, scaleRGB(starColor(ds), 0.20), ds.field.energy * 0.38);
  const g = ctx.createRadialGradient(w * 0.50, h * 0.48, 0, w * 0.5, h * 0.5, Math.max(w, h) * 0.72);
  g.addColorStop(0, rgba(activeTint, 0.48 + ds.field.energy * 0.10));
  g.addColorStop(0.48, rgba([3, 4, 11], 0.91));
  g.addColorStop(1, 'rgb(1,1,5)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
}
function drawStars(projector, ds) {
  ctx.save();
  const starTint = mixRGB(pale, cool, ds.field.bright * 0.4);
  for (const s of stars) {
    const p = projector(s.p); if (!p || p.z > 190) continue;
    const a = s.a * clamp(1 - p.z / 210, 0.08, 1) * (0.82 + ds.field.bright * 0.24);
    ctx.fillStyle = rgba(starTint, a);
    const r = Math.max(0.35, s.r * p.scale * 0.075);
    ctx.fillRect(p.x, p.y, r, r);
  }
  ctx.restore();
}
function drawOrbit(planet, index, projector, ds) {
  const pts = [];
  for (let i = 0; i <= q.orbitSteps; i++) pts.push(orbitPoint(planet, index, i / q.orbitSteps * Math.PI * 2, ds));
  ctx.beginPath(); let started = false;
  for (const wp of pts) {
    const p = projector(wp); if (!p) { started = false; continue; }
    if (!started) { ctx.moveTo(p.x, p.y); started = true; } else ctx.lineTo(p.x, p.y);
  }
  const color = orbitColor(ds, index);
  const alpha = 0.10 + ds.field.energy * 0.19 + ds.field.bright * 0.15 + ds.spectacle.anticipation * 0.07;
  ctx.save();
  ctx.strokeStyle = rgba(color, alpha);
  ctx.lineWidth = 0.65 + ds.field.perc * 0.48;
  ctx.shadowBlur = 4 + ds.glow * 9;
  ctx.shadowColor = rgba(color, 0.14 + ds.glow * 0.20);
  ctx.stroke(); ctx.restore();
}
function drawPlanetTrails(projector, t, ds) {
  const strength = clamp(0.04 + 0.52 * ds.field.harmonic + 0.38 * ds.field.motion + 0.12 * ds.field.energy);
  if (strength < 0.08) return;
  const steps = Math.round(7 + 17 * ds.field.harmonic + 10 * ds.field.motion);
  const dt = 0.16 + 0.08 * (1 - ds.field.energy);
  for (let index = 0; index < system.planets.length; index++) {
    const planet = system.planets[index];
    const color = orbitColor(ds, index);
    let prev = null;
    for (let i = steps; i >= 0; i--) {
      const pt = Math.max(0, t - i * dt);
      const pds = dynamicState(pt);
      const projected = projector(planetPosition(planet, index, pt, pds));
      if (!projected) { prev = null; continue; }
      if (prev) {
        const f = 1 - i / Math.max(1, steps);
        ctx.save();
        ctx.strokeStyle = rgba(color, strength * 0.12 * f * f);
        ctx.lineWidth = 0.45 + 0.85 * f;
        ctx.shadowBlur = 3 + 8 * strength;
        ctx.shadowColor = rgba(color, 0.16 * strength);
        ctx.beginPath(); ctx.moveTo(prev.x, prev.y); ctx.lineTo(projected.x, projected.y); ctx.stroke();
        ctx.restore();
      }
      prev = projected;
    }
  }
}

function drawResonanceLinks(positions, projector, ds) {
  const harmony = ds.field.harmonic;
  if (harmony < 0.08 || positions.length < 2) return;
  const color = mixRGB(cool, white, 0.22 + ds.field.bright * 0.34);
  const links = [];
  for (let i = 0; i < positions.length; i++) links.push([i, (i + 1) % positions.length]);
  if (harmony > 0.55 && positions.length >= 4) { links.push([0, 2], [1, 3]); }
  if (harmony > 0.78 && positions.length >= 5) links.push([0, 3], [1, 4]);
  ctx.save();
  ctx.lineWidth = 0.45 + harmony * 0.75;
  ctx.shadowBlur = 6 + harmony * 9;
  ctx.shadowColor = rgba(color, 0.10 + harmony * 0.18);
  for (const [a, b] of links) {
    const pa = projector(positions[a].world), pb = projector(positions[b].world);
    if (!pa || !pb) continue;
    const distanceFade = clamp(1 - Math.abs(pa.z - pb.z) / 80, 0.35, 1);
    ctx.strokeStyle = rgba(color, (0.018 + harmony * 0.12) * distanceFade);
    ctx.beginPath(); ctx.moveTo(pa.x, pa.y); ctx.lineTo(pb.x, pb.y); ctx.stroke();
  }
  ctx.restore();
}

function drawDebrisBelt(projector, ds) {
  if (!system.debris?.length) return;
  const activity = clamp(0.05 + 0.58 * ds.field.perc + 0.54 * ds.field.motion + 0.18 * ds.field.energy);
  const thickness = 0.4 + 3.8 * ds.field.motion + 2.2 * ds.field.width;
  const color = mixRGB(mixRGB(violet, cool, ds.field.bright), white, ds.field.energy * 0.14);
  ctx.save();
  for (const d of system.debris) {
    const a = d.phase + d.rate * ds.music.motionClock * (0.82 + ds.field.energy * 0.35);
    const r = d.orbit * (0.97 + ds.field.width * 0.08);
    let world = V(Math.cos(a) * r, Math.sin(a * 3 + d.phase) * thickness + d.inclination * r, Math.sin(a) * r);
    world = rotate(world, d.inclination * (0.6 + ds.field.width), ds.field.pan * 0.05, ds.cfg.planeTilt * 0.35);
    const p = projector(world); if (!p) continue;
    const alpha = d.alpha * activity * 0.15 * clamp(1 - p.z / 210, 0.22, 1);
    const size = Math.max(0.35, d.size * p.scale * 0.10);
    ctx.fillStyle = rgba(color, alpha);
    ctx.fillRect(p.x, p.y, size, size);
    if (ds.field.motion > 0.48) {
      const prevA = a - d.rate * (0.9 + ds.field.motion * 1.4);
      let prevWorld = V(Math.cos(prevA) * r, Math.sin(prevA * 3 + d.phase) * thickness + d.inclination * r, Math.sin(prevA) * r);
      prevWorld = rotate(prevWorld, d.inclination * (0.6 + ds.field.width), ds.field.pan * 0.05, ds.cfg.planeTilt * 0.35);
      const pp = projector(prevWorld);
      if (pp) {
        ctx.strokeStyle = rgba(color, alpha * 0.58); ctx.lineWidth = 0.45;
        ctx.beginPath(); ctx.moveTo(pp.x, pp.y); ctx.lineTo(p.x, p.y); ctx.stroke();
      }
    }
  }
  ctx.restore();
}

function drawMagneticArcs(projector, ds, t) {
  const strength = clamp(0.04 + 0.56 * ds.field.bright + 0.24 * ds.field.width + 0.20 * ds.field.harmonic);
  if (strength < 0.10) return;
  const count = 2 + Math.round(ds.field.bright * 4 + ds.field.harmonic * 2);
  const color = mixRGB(starColor(ds), cool, 0.42 + ds.field.bright * 0.38);
  for (let arc = 0; arc < count; arc++) {
    const pts = [];
    const phase = arc / count * Math.PI * 2 + t * (0.005 + arc * 0.0007);
    const radius = system.starRadius * (2.8 + arc * 0.55 + ds.field.width * 1.4);
    for (let i = 0; i <= 72; i++) {
      const a = i / 72 * Math.PI * 2;
      let wp = V(
        Math.cos(a) * radius,
        Math.sin(a * 2 + phase) * radius * (0.18 + ds.field.width * 0.18),
        Math.sin(a) * radius * (0.56 + ds.field.bright * 0.16)
      );
      wp = rotate(wp, 0.28 + arc * 0.08, phase * 0.17, ds.cfg.planeTilt * 0.28);
      pts.push(wp);
    }
    ctx.beginPath(); let started = false;
    for (const wp of pts) {
      const p = projector(wp); if (!p) { started = false; continue; }
      if (!started) { ctx.moveTo(p.x, p.y); started = true; } else ctx.lineTo(p.x, p.y);
    }
    ctx.save();
    ctx.strokeStyle = rgba(color, strength * (0.026 + 0.018 * (1 - arc / count)));
    ctx.lineWidth = 0.55 + ds.field.bright * 0.65;
    ctx.shadowBlur = 6 + ds.field.bright * 12;
    ctx.shadowColor = rgba(color, strength * 0.12);
    ctx.stroke(); ctx.restore();
  }
}

function drawRing(world, radius, tilt, projector, alpha, color = pale) {
  const pts = [];
  for (let i = 0; i <= 72; i++) {
    const a = i / 72 * Math.PI * 2;
    pts.push(add(rotate(V(Math.cos(a) * radius, 0, Math.sin(a) * radius), tilt, 0.2, 0), world));
  }
  ctx.beginPath(); let started = false;
  for (const wp of pts) {
    const p = projector(wp); if (!p) { started = false; continue; }
    if (!started) { ctx.moveTo(p.x, p.y); started = true; } else ctx.lineTo(p.x, p.y);
  }
  ctx.strokeStyle = rgba(color, alpha); ctx.lineWidth = 0.7; ctx.stroke();
}
function drawMusicField(projector, ds) {
  const color = starColor(ds);
  const energy = ds.field.energy, bright = ds.field.bright, beat = ds.beat;
  for (let layer = 0; layer < 3; layer++) {
    const r = system.starRadius * (2.15 + layer * 0.72 + energy * (0.35 + layer * 0.08));
    const pts = [];
    for (let i = 0; i <= 84; i++) {
      const a = i / 84 * Math.PI * 2;
      pts.push(rotate(V(Math.cos(a) * r, 0, Math.sin(a) * r), 0.32 + layer * 0.08, 0, ds.cfg.planeTilt * 0.35));
    }
    ctx.beginPath(); let started = false;
    for (const wp of pts) {
      const p = projector(wp); if (!p) { started = false; continue; }
      if (!started) { ctx.moveTo(p.x, p.y); started = true; } else ctx.lineTo(p.x, p.y);
    }
    ctx.strokeStyle = rgba(mixRGB(color, cool, bright * 0.35), 0.025 + energy * (0.055 + layer * 0.012) + bright * 0.025);
    ctx.lineWidth = 0.55; ctx.stroke();
  }
  if (beat > 0.04) {
    const p = projector(V(0, 0, 0));
    if (p) {
      const r = system.starRadius * p.scale * (1.25 + beat * 1.1);
      ctx.strokeStyle = rgba(mixRGB(color, white, 0.42), beat * 0.15);
      ctx.lineWidth = 0.8 + beat * 0.9;
      ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2); ctx.stroke();
    }
  }
}
function drawStar(projector, ds) {
  const p = projector(V(0, 0, 0)); if (!p) return;
  const color = starColor(ds);
  const bassSwell = 1 + ds.field.bass * 0.045;
  const energySwell = 1 + ds.field.energy * 0.075 + ds.field.bright * 0.035;
  const radius = system.starRadius * ds.cfg.starScale * bassSwell * energySwell * (1 + ds.beat * 0.018 + ds.spectacle.release * 0.10) * p.scale;
  const corona = radius * (1.9 + ds.field.energy * 0.85 + ds.field.bright * 0.48 + ds.spectacle.release * 0.55);
  ctx.save();
  let g = ctx.createRadialGradient(p.x, p.y, radius * 0.16, p.x, p.y, corona);
  g.addColorStop(0, rgba(color, 0.34 + ds.field.energy * 0.34 + ds.spectacle.release * 0.22));
  g.addColorStop(0.18, rgba(mixRGB(color, white, ds.field.bright * 0.45), 0.13 + ds.field.energy * 0.16));
  g.addColorStop(0.54, rgba(color, 0.025 + ds.field.energy * 0.05));
  g.addColorStop(1, rgba(color, 0));
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, p.y, corona, 0, Math.PI * 2); ctx.fill();
  const coreHighlight = mixRGB(color, white, 0.42 + ds.field.bright * 0.40);
  g = ctx.createRadialGradient(p.x - radius * 0.28, p.y - radius * 0.30, radius * 0.04, p.x, p.y, radius);
  g.addColorStop(0, rgba(coreHighlight, 1));
  g.addColorStop(0.25, rgba(color, 0.98));
  g.addColorStop(0.72, rgba(scaleRGB(color, 0.48), 0.95));
  g.addColorStop(1, rgba([20, 18, 25], 0.98));
  ctx.fillStyle = g; ctx.shadowBlur = 18 + ds.glow * 28; ctx.shadowColor = rgba(color, 0.32 + ds.glow * 0.42);
  ctx.beginPath(); ctx.arc(p.x, p.y, radius, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
function drawPlanetSprite(item, projector, ds) {
  const p = projector(item.world); if (!p) return;
  const r = Math.max(1.5, item.planet.radius * p.scale * (1 + ds.field.bass * 0.025));
  const base = planetPalette[item.index % planetPalette.length];
  const spectral = colorDrive(ds);
  const reactive = mixRGB(base, spectral > 0.48 ? cool : warm, 0.08 + spectral * 0.34 + ds.field.energy * 0.08);
  const highlight = mixRGB(reactive, white, 0.34 + ds.field.bright * 0.34);
  ctx.save();
  const atmosphere = r * (1.22 + ds.field.bright * 0.38 + ds.field.width * 0.22 + ds.field.motion * 0.12);
  const halo = ctx.createRadialGradient(p.x, p.y, r * 0.72, p.x, p.y, atmosphere);
  halo.addColorStop(0, rgba(reactive, 0.045 + ds.field.energy * 0.07 + ds.field.bright * 0.10));
  halo.addColorStop(0.55, rgba(reactive, 0.018 + ds.field.bright * 0.05 + ds.field.motion * 0.035));
  halo.addColorStop(1, rgba(reactive, 0));
  ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(p.x, p.y, atmosphere, 0, Math.PI * 2); ctx.fill();
  const g = ctx.createRadialGradient(p.x - r * 0.35, p.y - r * 0.35, r * 0.05, p.x, p.y, r);
  g.addColorStop(0, rgba(highlight, 0.96));
  g.addColorStop(0.24, rgba(reactive, 0.94));
  g.addColorStop(0.70, rgba(scaleRGB(reactive, 0.24), 0.98));
  g.addColorStop(1, rgba([2, 3, 8], 1));
  ctx.fillStyle = g; ctx.shadowBlur = 5 + ds.glow * 13; ctx.shadowColor = rgba(reactive, 0.13 + ds.glow * 0.30);
  ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = rgba(highlight, 0.09 + ds.field.bright * 0.16); ctx.lineWidth = 0.65; ctx.stroke();
  ctx.restore();
  const musicRing = clamp(0.04 + ds.field.harmonic * 0.30 + ds.field.bright * 0.22 + ds.field.width * 0.12);
  if (item.planet.ringed || musicRing > 0.22) {
    const ringAlpha = (item.planet.ringed ? 0.11 : 0.02) + musicRing * 0.34;
    drawRing(item.world, item.planet.radius * (1.9 + ds.field.width * 0.46 + item.index * 0.03), item.planet.inclination * 1.4 + 0.28, projector, ringAlpha, reactive);
  }
}
function drawRhythmWaves(projector, ds) {
  const pulse = clamp(Math.max(ds.beat, ds.field.onset * 0.52) * (0.35 + ds.field.perc * 0.95));
  if (pulse < 0.035 || !system.planets.length) return;
  const outer = system.planets.at(-1).orbit * ds.cfg.orbitScale * ds.orbitCompression * ds.orbitBreath;
  const progress = clamp(1 - ds.beat);
  const color = mixRGB(starColor(ds), white, 0.34 + ds.field.bright * 0.30);
  for (let layer = 0; layer < 2; layer++) {
    const radius = outer * clamp(0.18 + progress * 0.86 - layer * 0.12, 0.12, 1.06);
    const pts = [];
    for (let i = 0; i <= 88; i++) {
      const a = i / 88 * Math.PI * 2;
      let wp = V(Math.cos(a) * radius, Math.sin(a * 2) * ds.field.motion * 0.8, Math.sin(a) * radius);
      wp = rotate(wp, 0.06 + ds.field.width * 0.10, ds.field.pan * 0.04, ds.cfg.planeTilt * 0.4);
      pts.push(wp);
    }
    ctx.beginPath(); let started = false;
    for (const wp of pts) {
      const p = projector(wp); if (!p) { started = false; continue; }
      if (!started) { ctx.moveTo(p.x, p.y); started = true; } else ctx.lineTo(p.x, p.y);
    }
    ctx.save();
    ctx.strokeStyle = rgba(color, pulse * (0.16 - layer * 0.045));
    ctx.lineWidth = 0.75 + pulse * 0.85;
    ctx.shadowBlur = 5 + pulse * 10; ctx.shadowColor = rgba(color, pulse * 0.16);
    ctx.stroke(); ctx.restore();
  }
}

function drawSpectacle(projector, ds) {
  if (!ds.spectacle.event || ds.spectacle.release < 0.03) return;
  const release = ds.spectacle.release;
  const elapsed = Math.max(0, time - ds.spectacle.event.time);
  const color = mixRGB(starColor(ds), white, 0.38);
  for (let layer = 0; layer < 2; layer++) {
    const radius = 9 + elapsed * 13 + layer * 2.4;
    const pts = [];
    for (let i = 0; i <= 100; i++) {
      const a = i / 100 * Math.PI * 2;
      pts.push(rotate(V(Math.cos(a) * radius, 0, Math.sin(a) * radius), 0.35, 0, 0.14));
    }
    ctx.beginPath(); let started = false;
    for (const wp of pts) {
      const p = projector(wp); if (!p) { started = false; continue; }
      if (!started) { ctx.moveTo(p.x, p.y); started = true; } else ctx.lineTo(p.x, p.y);
    }
    ctx.strokeStyle = rgba(layer ? violet : color, release * (0.25 - layer * 0.06));
    ctx.lineWidth = 1.15; ctx.stroke();
  }
}

function render(t) {
  const ds = dynamicState(t);
  const positions = system.planets.map((planet, index) => ({ planet, world: planetPosition(planet, index, t, ds), index }));
  const followPoint = positions.at(-1)?.world || V(0, 0, 0);
  const cam = cameraAt(t, ds, followPoint), projector = makeProjector(cam);
  drawAmbient(ds); drawStars(projector, ds);
  drawDebrisBelt(projector, ds);
  drawPlanetTrails(projector, t, ds);
  for (const item of positions) drawOrbit(item.planet, item.index, projector, ds);
  drawResonanceLinks(positions, projector, ds);
  drawMagneticArcs(projector, ds, t);
  drawMusicField(projector, ds);
  drawRhythmWaves(projector, ds);
  drawSpectacle(projector, ds);
  const sprites = positions.map(item => ({ ...item, kind: 'planet', p: projector(item.world) })).filter(item => item.p);
  const starProjection = projector(V(0, 0, 0));
  if (starProjection) sprites.push({ kind: 'star', p: starProjection });
  sprites.sort((a, b) => b.p.z - a.p.z);
  for (const item of sprites) {
    if (item.kind === 'star') drawStar(projector, ds);
    else drawPlanetSprite(item, projector, ds);
  }
  const sec = sectionAt(t);
  liveState = {
    song,
    time: +t.toFixed(3),
    section: sec?.motif_id || 'FREE',
    repeat: sec?.repeat || false,
    persistent_body_ids: ['star', ...system.planets.map(p => p.id)],
    visible_bodies: system.planets.length + 1,
    planet_1_position: positions[0] ? [positions[0].world.x, positions[0].world.y, positions[0].world.z].map(v => +v.toFixed(3)) : null,
    pressure: +ds.pressure.toFixed(3),
    energy_raw: +ds.music.energy.toFixed(3),
    bass_raw: +ds.music.bass.toFixed(3),
    brightness_raw: +ds.music.brightness.toFixed(3),
    stereo_width_raw: +ds.music.width.toFixed(3),
    energy: +ds.field.energy.toFixed(3),
    bass: +ds.field.bass.toFixed(3),
    brightness: +ds.field.bright.toFixed(3),
    stereo_width: +ds.field.width.toFixed(3),
    percussiveness: +ds.field.perc.toFixed(3),
    harmonicity: +ds.field.harmonic.toFixed(3),
    spectral_motion: +ds.field.motion.toFixed(3),
    color_drive: +colorDrive(ds).toFixed(3),
    orbit_scale: +(ds.cfg.orbitScale * ds.orbitCompression * ds.orbitBreath).toFixed(3),
    plane_tilt: +ds.cfg.planeTilt.toFixed(3),
    anticipation: +ds.spectacle.anticipation.toFixed(3),
    release: +ds.spectacle.release.toFixed(3),
    spectacle: ds.spectacle.event?.kind || null,
    camera_mode: mode,
    camera_distance: +len(cam.pos).toFixed(2),
    quality,
  };
  window.__BALLET_STATE__ = liveState;
  if (debugEnabled) $('#debug').textContent = JSON.stringify(liveState, null, 2);
}

function resize() {
  const d = q.dpr, w = innerWidth, h = innerHeight;
  canvas.width = Math.floor(w * d); canvas.height = Math.floor(h * d);
  canvas.style.width = w + 'px'; canvas.style.height = h + 'px';
  ctx.setTransform(d, 0, 0, d, 0, 0);
}
function buildStars() {
  const rng = new Rng(plan.metadata.deterministic_seed + ':stars-v2'); stars = [];
  const count = Math.max(90, Math.round(q.dust * Math.max(0.25, plan.global.density_budget * 0.65)));
  for (let i = 0; i < count; i++) {
    const r = rng.range(60, 165), th = rng.range(0, Math.PI * 2), ph = Math.acos(rng.range(-1, 1));
    stars.push({ p: V(r * Math.sin(ph) * Math.cos(th), r * Math.cos(ph) * 0.78, r * Math.sin(ph) * Math.sin(th)), a: rng.range(0.07, 0.42), r: rng.range(0.35, 1.25) });
  }
}
function formatTime(t) { return `${Math.floor(t / 60)}:${Math.floor(t % 60).toString().padStart(2, '0')}`; }
function pauseMedia() { if (media && !media.paused) media.pause(); }
function seekTo(t) { time = clamp(t, 0, plan.metadata.duration); if (media) { pauseMedia(); try { media.currentTime = time; } catch {} } paused = true; updateQuery(); }
async function togglePlayback() {
  if (media) {
    if (paused) {
      try {
        if (media.readyState < 1) await new Promise((resolve, reject) => { media.addEventListener('loadedmetadata', resolve, { once: true }); media.addEventListener('error', reject, { once: true }); });
        media.currentTime = time;
        await media.play(); paused = false;
      } catch (err) { console.warn('audio playback unavailable', err); paused = true; }
    } else { time = media.currentTime; media.pause(); paused = true; }
  } else paused = !paused;
  last = performance.now(); updateQuery();
}
function updateQuery() { const n = new URLSearchParams(location.search); n.set('song', song); n.set('t', time.toFixed(2)); n.set('paused', paused ? '1' : '0'); history.replaceState(null, '', '?' + n); }
function rebuildSections() {
  const el = $('#sections'); el.innerHTML = '';
  for (const s of plan.sections) {
    const b = document.createElement('button'); b.textContent = s.motif_id + (s.repeat ? ' ↺' : ''); b.style.flexGrow = String(Math.max(1, s.end - s.start));
    b.title = `${s.motif_id} ${s.start.toFixed(2)}–${s.end.toFixed(2)}s`; b.onclick = () => seekTo(s.start + 0.02); el.appendChild(b);
  }
}
function frame(now) {
  if (!paused) {
    if (media && !media.paused) time = Math.min(plan.metadata.duration, media.currentTime);
    else if (!media) time = Math.min(plan.metadata.duration, time + (now - last) / 1000);
    if (time >= plan.metadata.duration) { paused = true; pauseMedia(); }
  }
  last = now; render(time);
  $('#timeline').value = String(Math.round(time / plan.metadata.duration * 1000)); $('#time').value = formatTime(time);
  $('#play').textContent = paused ? '▶' : '❚❚'; $('#mode').textContent = mode.toUpperCase();
  requestAnimationFrame(frame);
}

async function boot() {
  const base = await fetch('/public/plans/index.json').then(r => { if (!r.ok) throw new Error('fixture index ' + r.status); return r.json(); });
  let real = []; try { const r = await fetch('/public/real-plans/index.json', { cache: 'no-store' }); if (r.ok) real = await r.json(); } catch {}
  fixtures = [...base, ...real]; if (!fixtures.some(f => f.id === song)) song = fixtures[0].id; currentItem = fixtures.find(f => f.id === song);
  $('#song').innerHTML = fixtures.map(f => `<option value="${f.id}" ${f.id === song ? 'selected' : ''}>${f.label || f.id.replaceAll('_', ' ')}</option>`).join('');
  const planUrl = currentItem.path || `/public/plans/${encodeURIComponent(song)}.json`;
  plan = await fetch(planUrl).then(r => { if (!r.ok) throw new Error('scene plan ' + r.status); return r.json(); });
  time = clamp(Number.isFinite(requestedTime) ? requestedTime : 0, 0, plan.metadata.duration);
  if (currentItem.audio) {
    media = new Audio(currentItem.audio); media.preload = 'auto';
    media.addEventListener('ended', () => { time = plan.metadata.duration; paused = true; updateQuery(); });
    media.addEventListener('loadedmetadata', () => { if (Number.isFinite(time)) media.currentTime = time; });
  }
  buildReactivityTimeline(); buildConfigurationTimeline(); system = buildSystem(); buildStars(); rebuildSections(); resize();
  $('#status').textContent = (currentItem.real ? 'REAL TRACK • ' : '') + `${system.planets.length + 1} PERSISTENT BODIES`;
  if (media && params.get('paused') === '0') paused = true;
  window.__BALLET_READY__ = true; last = performance.now(); requestAnimationFrame(frame);
}

$('#play').onclick = () => { togglePlayback(); };
$('#mode').onclick = () => { mode = mode === 'director' ? 'follow' : mode === 'follow' ? 'explore' : 'director'; canvas.style.cursor = mode === 'explore' ? 'grab' : 'default'; updateQuery(); };
$('#timeline').oninput = () => seekTo(Number($('#timeline').value) / 1000 * plan.metadata.duration);
$('#song').onchange = () => { const n = new URLSearchParams(location.search); n.set('song', $('#song').value); n.set('t', '0'); n.set('paused', '1'); location.search = n.toString(); };
addEventListener('resize', resize);
addEventListener('keydown', e => { if (e.code === 'Space') { e.preventDefault(); $('#play').click(); } if (e.key === 'd') $('#debug').classList.toggle('hidden'); if (e.key === 'h') document.querySelectorAll('.controls,.sections,.title-lockup,.status').forEach(el => el.classList.toggle('hidden')); });
canvas.addEventListener('pointerdown', e => { if (mode !== 'explore') return; dragging = true; lastPointer = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); canvas.style.cursor = 'grabbing'; });
canvas.addEventListener('pointermove', e => { if (!dragging || mode !== 'explore') return; const dx = e.clientX - lastPointer[0], dy = e.clientY - lastPointer[1]; exploreYaw -= dx * 0.006; explorePitch = clamp(explorePitch - dy * 0.005, -1.1, 1.1); lastPointer = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', () => { dragging = false; canvas.style.cursor = mode === 'explore' ? 'grab' : 'default'; });
canvas.addEventListener('wheel', e => { if (mode === 'explore') { e.preventDefault(); exploreDistance = clamp(exploreDistance + e.deltaY * 0.04, 28, 150); } }, { passive: false });

boot().catch(err => { console.error(err); document.body.insertAdjacentHTML('beforeend', `<div class="fatal">${String(err)}</div>`); });
