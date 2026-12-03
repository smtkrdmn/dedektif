// Shot-plan math shared by the browser preview (index.html) and the baker (bake.mjs).
// Coordinates are Blender's: x right, y depth, z up, metres. Lens in mm (36 mm sensor, fit to height).

export const SENSOR_MM = 36;

const lerp = (a, b, u) => a + (b - a) * u;
const smooth = (u) => u * u * (3 - 2 * u);

function catmull(p0, p1, p2, p3, u) {
  const u2 = u * u, u3 = u2 * u;
  return p1.map((_, i) =>
    0.5 * (2 * p1[i] + (-p0[i] + p2[i]) * u + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * u2 +
      (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * u3));
}

export function segmentAt(plan, t) {
  const segs = plan.segments;
  for (const s of segs) if (t >= s.t0 && t < s.t1) return s;
  return segs[segs.length - 1];
}

export function cameraAt(plan, t) {
  const seg = segmentAt(plan, t);
  const k = seg.keys;
  if (k.length === 1) return { pos: k[0].pos, target: k[0].target, lens: k[0].lens, segment: seg.label };
  let i = 0;
  while (i < k.length - 2 && t >= k[i + 1].t) i++;
  const a = k[i], b = k[i + 1];
  const u = Math.min(1, Math.max(0, (t - a.t) / (b.t - a.t)));
  const prev = k[Math.max(0, i - 1)], next = k[Math.min(k.length - 1, i + 2)];
  return {
    pos: catmull(prev.pos, a.pos, b.pos, next.pos, u),
    target: catmull(prev.target, a.target, b.target, next.target, u),
    lens: lerp(a.lens, b.lens, u),
    segment: seg.label,
  };
}

const toMin = (s) => { const [h, m] = s.split(":").map(Number); return h * 60 + m; };

export function clockAt(plan, t) {
  const c = plan.clock || [];
  if (!c.length) return null;
  if (t <= c[0].t) return toMin(c[0].time);
  for (let i = 0; i < c.length - 1; i++) {
    if (t <= c[i + 1].t) {
      const u = smooth((t - c[i].t) / (c[i + 1].t - c[i].t));
      return lerp(toMin(c[i].time), toMin(c[i + 1].time), u);
    }
  }
  return toMin(c[c.length - 1].time);
}

export function fadeAt(plan, t) {
  for (const f of plan.fades || []) {
    if (t >= f.t0 && t <= f.t1) return lerp(f.from, f.to, (t - f.t0) / (f.t1 - f.t0));
  }
  return 1;
}

export const activeAt = (list, t) => (list || []).find((c) => t >= c.t0 && t < c.t1) || null;

export function bake(plan) {
  const n = Math.round(plan.duration * plan.fps);
  const frames = [];
  for (let f = 0; f < n; f++) {
    const t = f / plan.fps;
    const cam = cameraAt(plan, t);
    const cap = activeAt(plan.captions, t);
    const title = activeAt(plan.titles, t);
    frames.push({
      f, t: +t.toFixed(4),
      pos: cam.pos.map((v) => +v.toFixed(4)),
      target: cam.target.map((v) => +v.toFixed(4)),
      lens: +cam.lens.toFixed(3),
      clock: clockAt(plan, t),
      fade: +fadeAt(plan, t).toFixed(4),
      caption: cap ? { text: cap.text, age: +(t - cap.t0).toFixed(4) } : null,
      title: title ? { text: title.text, y: title.y ?? 0.12, age: +(t - title.t0).toFixed(4) } : null,
      segment: cam.segment,
    });
  }
  return { name: plan.name, fps: plan.fps, width: 1080, height: 1920, frames };
}

export const vfovDeg = (lens) => (2 * Math.atan(SENSOR_MM / 2 / lens) * 180) / Math.PI;
