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

let plan, fixtures, currentItem, media = null, stars = [], system = null;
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
function angleDelta(a, b) { let d = (b - a + Math.PI) % (Math.PI * 2) - Math.PI; if (d < -Math.PI) d += Math.PI * 2; return d; }

function curveAt(t) {
  const s = plan.curves.samples;
  if (!s.length) return { energy: 0, pan: 0, width: 0, harmonicity: 0, percussiveness: 0, spectral_motion: 0, onset: 0, bass: 0, brightness: 0, anticipation: 0, next_transition: null, time_to_transition: null };
  if (t <= s[0].t) return s[0];
  if (t >= s.at(-1).t) return s.at(-1);
  let lo = 0, hi = s.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (s[m].t <= t) lo = m; else hi = m; }
  const a = s[lo], b = s[hi], f = clamp((t - a.t) / (b.t - a.t)), n = {};
  for (const k of ['energy', 'pan', 'width', 'harmonicity', 'percussiveness', 'spectral_motion', 'onset', 'bass', 'brightness', 'anticipation']) n[k] = lerp(a[k], b[k], f);
  n.next_transition = a.next_transition ?? b.next_transition;
  n.time_to_transition = a.time_to_transition === null ? b.time_to_transition : a.time_to_transition;
  return n;
}
function sectionAt(t) { return plan.sections.find(s => t >= s.start && t < s.end) || plan.sections.at(-1) || null; }
function sectionIndexAt(t) { return plan.sections.findIndex(s => t >= s.start && t < s.end); }
function barAt(t) { return plan.bars.find(b => t >= b.start && t < b.end) || plan.bars.at(-1) || null; }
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
    orbitScale: clamp(0.88 + (m.base_spread - 0.75) * 0.14, 0.84, 1.18),
    planeTilt: clamp(m.plane_tilt * 0.48, -0.36, 0.36),
    inclinationScale: clamp(0.62 + m.fragility * 0.62, 0.58, 1.28),
    eccentricity: clamp(0.025 + m.fragility * 0.105, 0.025, 0.15),
    starScale: clamp(0.9 + m.massiveness * 0.25, 0.9, 1.15),
    ringStrength: clamp(0.12 + m.fragility * 0.33, 0.12, 0.42),
    articulation: m.articulation,
  };
}
function blendConfig(a, b, f) {
  const out = {};
  for (const k of Object.keys(a)) out[k] = lerp(a[k], b[k], f);
  return out;
}
function configurationAt(t) {
  if (!plan.sections.length) return motifConfig('FREE');
  let idx = sectionIndexAt(t);
  if (idx < 0) idx = plan.sections.length - 1;
  const sec = plan.sections[idx];
  const cur = motifConfig(sec.motif_id);
  if (idx <= 0) return cur;
  const prev = motifConfig(plan.sections[idx - 1].motif_id);
  const blendWindow = Math.min(7.0, Math.max(3.5, (sec.end - sec.start) * 0.28));
  const f = smooth((t - sec.start) / blendWindow);
  return blendConfig(prev, cur, f);
}

function spectacleAt(t) {
  let best = { anticipation: 0, release: 0, strength: 0, event: null, index: -1 };
  plan.events.transitions.forEach((event, index) => {
    const dt = t - event.time;
    const strong = event.kind === 'collapse-release' ? 1 : 0.52;
    let anticipation = 0, release = 0;
    if (dt >= -7 && dt < 0) anticipation = smooth((dt + 7) / 7) * event.novelty * strong;
    if (dt >= 0 && dt < 5.5) release = Math.exp(-dt / 2.2) * event.novelty * strong;
    const score = Math.max(anticipation, release);
    if (score > Math.max(best.anticipation, best.release)) best = { anticipation, release, strength: event.novelty * strong, event, index };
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
  return { starRadius, planets };
}

function dynamicState(t) {
  const c = curveAt(t), b = barAt(t), cfg = configurationAt(t), spectacle = spectacleAt(t);
  const pressure = b?.pressure ?? c.energy * 0.65;
  const beat = Math.max(eventPulse(plan.events.beats, t, 0.20), eventPulse(plan.events.onsets, t, 0.10) * 0.35);
  const resonance = Math.max(spectacle.anticipation, spectacle.release * 0.72);
  const orbitCompression = 1 - pressure * 0.09 - spectacle.anticipation * 0.08 + spectacle.release * 0.13;
  const planeAlignment = 1 - spectacle.anticipation * 0.86 - pressure * 0.08;
  return { c, b, cfg, spectacle, pressure, beat, resonance, orbitCompression, planeAlignment };
}

function planetPosition(planet, index, t, ds) {
  const count = system.planets.length;
  const natural = planet.phase + t * planet.rate * (0.93 + ds.pressure * 0.22);
  const alignmentTarget = 0.35 + index * (Math.PI * 2 / count);
  const aligned = natural + angleDelta(natural, alignmentTarget) * clamp(ds.resonance * 0.9);
  const focus = ds.spectacle.index >= 0 ? ds.spectacle.index % count : -1;
  const sling = focus === index ? 1 + ds.spectacle.release * 0.22 : 1;
  const r = planet.orbit * ds.cfg.orbitScale * ds.orbitCompression * sling;
  const ecc = clamp(planet.eccentricity + ds.cfg.eccentricity * 0.45, 0.02, 0.16);
  let p = V(Math.cos(aligned) * r * (1 + ecc), 0, Math.sin(aligned) * r * (1 - ecc));
  const inc = planet.inclination * ds.cfg.inclinationScale * ds.planeAlignment;
  p = rotate(p, inc, 0, ds.cfg.planeTilt * ds.planeAlignment);
  return p;
}
function orbitPoint(planet, index, a, ds) {
  const focus = ds.spectacle.index >= 0 ? ds.spectacle.index % system.planets.length : -1;
  const sling = focus === index ? 1 + ds.spectacle.release * 0.22 : 1;
  const r = planet.orbit * ds.cfg.orbitScale * ds.orbitCompression * sling;
  const ecc = clamp(planet.eccentricity + ds.cfg.eccentricity * 0.45, 0.02, 0.16);
  let p = V(Math.cos(a) * r * (1 + ecc), 0, Math.sin(a) * r * (1 - ecc));
  const inc = planet.inclination * ds.cfg.inclinationScale * ds.planeAlignment;
  return rotate(p, inc, 0, ds.cfg.planeTilt * ds.planeAlignment);
}

function cameraAt(t, ds, followPoint = null) {
  if (mode === 'follow' && followPoint) return { pos: add(followPoint, V(13, 7, 19)), target: followPoint, fov: 42 };
  if (mode === 'explore') {
    const cp = Math.cos(explorePitch), sp = Math.sin(explorePitch), cy = Math.cos(exploreYaw), sy = Math.sin(exploreYaw);
    return { pos: V(exploreDistance * cp * cy, exploreDistance * sp, exploreDistance * cp * sy), target: V(0, 0, 0), fov: 45 };
  }
  const progress = t / plan.metadata.duration;
  const finalPull = progress > 0.965 ? smooth((progress - 0.965) / 0.035) : 0;
  const angle = 0.72 + t * 0.0165;
  const distance = 74 + finalPull * 16;
  const height = 25 + Math.sin(t * 0.006) * 4 + finalPull * 8;
  return {
    pos: V(Math.cos(angle) * distance, height, Math.sin(angle) * distance),
    target: V(ds.c.pan * (1.5 + ds.c.width * 2.5), 0, 0),
    fov: 44 + finalPull * 2,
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
  return `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${a})`;
}
const pale = [202, 215, 255], violet = [181, 166, 246], blue = [103, 137, 213], white = [241, 244, 255], warm = [226, 217, 190];

function drawAmbient(ds) {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const g = ctx.createRadialGradient(w * 0.50, h * 0.48, 0, w * 0.5, h * 0.5, Math.max(w, h) * 0.72);
  g.addColorStop(0, rgba([7, 9, 18], 0.46 + ds.c.energy * 0.04));
  g.addColorStop(0.56, rgba([2, 3, 9], 0.92));
  g.addColorStop(1, 'rgb(1,1,5)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
}
function drawStars(projector) {
  ctx.save();
  for (const s of stars) {
    const p = projector(s.p); if (!p || p.z > 190) continue;
    const a = s.a * clamp(1 - p.z / 210, 0.08, 1);
    ctx.fillStyle = rgba(pale, a);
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
  ctx.strokeStyle = rgba(index % 2 ? violet : blue, 0.13 + ds.spectacle.anticipation * 0.10);
  ctx.lineWidth = 0.8;
  ctx.stroke();
}
function drawRing(world, radius, tilt, projector, alpha) {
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
  ctx.strokeStyle = rgba(pale, alpha); ctx.lineWidth = 0.7; ctx.stroke();
}
function drawStar(projector, ds) {
  const p = projector(V(0, 0, 0)); if (!p) return;
  const radius = system.starRadius * ds.cfg.starScale * (1 + ds.beat * 0.012 + ds.spectacle.release * 0.12) * p.scale;
  const corona = radius * (1.8 + ds.spectacle.release * 0.8);
  ctx.save();
  let g = ctx.createRadialGradient(p.x, p.y, radius * 0.2, p.x, p.y, corona);
  g.addColorStop(0, rgba(warm, 0.42 + ds.spectacle.release * 0.35));
  g.addColorStop(0.2, rgba(pale, 0.17 + ds.spectacle.release * 0.23));
  g.addColorStop(1, rgba(violet, 0));
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, p.y, corona, 0, Math.PI * 2); ctx.fill();
  g = ctx.createRadialGradient(p.x - radius * 0.25, p.y - radius * 0.27, radius * 0.05, p.x, p.y, radius);
  g.addColorStop(0, rgba(white, 0.98));
  g.addColorStop(0.28, rgba(warm, 0.95));
  g.addColorStop(0.72, rgba([123, 128, 156], 0.88));
  g.addColorStop(1, rgba([25, 28, 42], 0.96));
  ctx.fillStyle = g; ctx.shadowBlur = 20 + ds.spectacle.release * 28; ctx.shadowColor = rgba(pale, 0.35 + ds.spectacle.release * 0.4);
  ctx.beginPath(); ctx.arc(p.x, p.y, radius, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
function drawPlanetSprite(item, projector, ds) {
  const p = projector(item.world); if (!p) return;
  const r = Math.max(1.5, item.planet.radius * p.scale);
  ctx.save();
  const g = ctx.createRadialGradient(p.x - r * 0.35, p.y - r * 0.35, r * 0.05, p.x, p.y, r);
  const hi = Math.round(185 * item.planet.shade);
  g.addColorStop(0, rgba([hi, hi + 8, Math.min(255, hi + 25)], 0.88));
  g.addColorStop(0.22, rgba([68, 76, 103], 0.92));
  g.addColorStop(0.68, rgba([14, 17, 28], 0.98));
  g.addColorStop(1, rgba([2, 3, 8], 1));
  ctx.fillStyle = g; ctx.shadowBlur = 8; ctx.shadowColor = rgba(pale, 0.18);
  ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = rgba(pale, 0.12); ctx.lineWidth = 0.6; ctx.stroke();
  ctx.restore();
  if (item.planet.ringed) drawRing(item.world, item.planet.radius * 2.0, item.planet.inclination * 1.4 + 0.28, projector, ds.cfg.ringStrength * 0.65);
}
function drawSpectacle(projector, ds) {
  if (!ds.spectacle.event || ds.spectacle.release < 0.03) return;
  const release = ds.spectacle.release;
  const elapsed = Math.max(0, time - ds.spectacle.event.time);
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
    ctx.strokeStyle = rgba(layer ? violet : white, release * (0.28 - layer * 0.07));
    ctx.lineWidth = 1.2; ctx.stroke();
  }
}

function render(t) {
  const ds = dynamicState(t);
  const positions = system.planets.map((planet, index) => ({ planet, world: planetPosition(planet, index, t, ds), index }));
  const followPoint = positions.at(-1)?.world || V(0, 0, 0);
  const cam = cameraAt(t, ds, followPoint), projector = makeProjector(cam);
  drawAmbient(ds); drawStars(projector);
  for (const item of positions) drawOrbit(item.planet, item.index, projector, ds);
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
    pressure: +ds.pressure.toFixed(3),
    orbit_scale: +ds.cfg.orbitScale.toFixed(3),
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
  system = buildSystem(); buildStars(); rebuildSections(); resize();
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
