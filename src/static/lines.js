/* The line field: four ribbons of strands (13 each, 9 on phones), exactly one of them red.
   "Complex projects, clear execution" as a drawing: strands start as a tangle and end in order.
   Each formation maps (ribbon g, strand m, position t from 0 to 1) to a point on the canvas. */
const TAU = Math.PI * 2;
const RIBBONS = 4;
const PER = window.matchMedia('(max-width: 40rem)').matches ? 9 : 13;
const ALL = RIBBONS * PER;
const RED = { g: 1, m: (PER - 1) / 2 };
const mix = (a, b, t) => a + (b - a) * t;
const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const smooth = (a, b, t) => { const x = clamp((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

/* Shape of the four tangled ribbons: frequency, phases, harmonic, twist, direction, spread. */
const TANGLE = [
  { f: 1.541, a: .448, b: 5.356, c: 4.208, h: .232, k: .184, s: -1, q: 1.062 },
  { f: 1.779, a: .472, b: 1.57, c: 5.542, h: .404, k: .149, s: -1, q: .951 },
  { f: 1.618, a: .611, b: .024, c: 2.958, h: .431, k: .108, s: 1, q: .528 },
  { f: 1.24, a: .062, b: 1.167, c: 4.923, h: .339, k: .104, s: -1, q: 1.258 },
];

/* Curls of the approach band; the red one draws the loop of the logo. */
const CURLS = [
  { f: 4.114, a: .404, k: .157, s: -1, r: .823 },
  { f: 4.7, a: .5, k: .136, s: 1, r: 1 },
  { f: 4.488, a: .311, k: .065, s: 1, r: .828 },
  { f: 4.22, a: .098, k: .288, s: 1, r: 1.172 },
];

function loops(g, u, t, state) {
  const p = TANGLE[g];
  const a = TAU * (p.f * t * p.s + p.a + u * p.k + state.drift) + state.px * .22;
  return [
    Math.sin(a) + p.h * Math.sin(1.9 * a + p.b + u * p.q),
    .92 * Math.cos(1.07 * a + p.c + u * p.q * .6 + state.py * .2) + p.h * .7 * Math.cos(2.2 * a + p.b),
  ];
}

/* Along state.base to the column, round the corner, down to the bottom edge. The strands of a
   ribbon keep parallel through the bend and close up on the way down. s < 0 is the run-in. */
function rail(s, u, from, column, h, state) {
  const { base, spread } = state;
  const way = Math.sign(column - from) || 1;
  const radius = Math.max(.01, Math.min(state.radius, Math.abs(column - from)));
  const flat = Math.abs(column - from) - radius;
  const bend = radius * Math.PI / 2;
  const total = flat + bend + h * 1.02 - base - radius;
  /* A third of the points each for the run, the bend and the drop: the bend stays round. */
  const d = s < 0 ? s * Math.abs(column - from) * .6 : s < .33 ? s / .33 * flat : s < .67 ? flat + (s - .33) / .34 * bend : mix(flat + bend, total, (s - .67) / .33);
  const v = u * spread * (1 - smooth(flat, total, d));
  if (d <= flat) return [from + way * d, base - v];
  if (d >= flat + bend) return [column + way * v, base + radius + d - flat - bend];
  const a = (d - flat) / radius;
  return [column - way * radius + way * (radius + v) * Math.sin(a), base + radius - (radius + v) * Math.cos(a)];
}

const FORMATIONS = {
  /* Hero: the strands leave the tangle, run below the headline and turn down into the four
     column lines of the page. With order = 1 only those lines are left. */
  hero(g, m, t, w, h, state) {
    const u = m / (PER - 1) - .5;
    const { order, base } = state;
    const cx = w * state.cx, cy = h * state.cy;
    const straight = smooth(.3, 1, order);
    const column = state.columns[g];
    const envelope = smooth(0, .2, t) * (1 - order);
    const [ox, oy] = loops(g, u, t, state);
    const x = mix(cx + (g - 1.5) * w * .07 + u * w * .14, cx + u * w * .03, smooth(0, .3, t)) + state.rx * envelope * ox;
    let y = mix(-.14 * h, cy, smooth(0, .42, t)) + state.ry * envelope * oy;
    /* The tangle never hangs into the text below the headline. */
    const soft = base - 40;
    if (y > soft) y = base - 40 * Math.exp((soft - y) / 40);
    const [railX, railY] = rail((t - .74) / .26, u * (1 - straight), mix(cx, column, straight), column, h, state);
    const settle = smooth(.42, .74, t);
    return [mix(mix(x, column, straight), railX, settle), mix(y, railY, settle)];
  },
  /* Complex Services: many parties, one direction. */
  converge(g, m, t, w, h) {
    const order = [3, 2, 0, 1][g];
    const source = (order * PER + m) / (ALL - 1);
    const rank = g * PER + m - (RED.g * PER + RED.m);
    const s = smooth(.06, .66, t + (m / PER - .5) * .08);
    const wave = Math.sin(TAU * (t * 1.1 + g * .27)) * .07 * (1 - s);
    return [mix(-.04, 1.04, t) * w, (mix(.02 + .96 * source, .55 + rank / ALL * .354, s) + wave) * h];
  },
  /* Strategic Advisory: options branch, one path is taken. */
  branch(g, m, t, w, h) {
    const bucket = Math.floor(m / PER * 3) - 1;
    const inner = (m - (bucket + 1) * PER / 3) / (PER / 3) - .5;
    const first = (g < 2 ? -1 : 1) * .235 * smooth(.12, .40, t);
    const second = (g % 2 ? 1 : -1) * .118 * smooth(.38, .62, t);
    const third = bucket * .040 * smooth(.60, .82, t);
    const width = mix(((g * PER + m + .5) / ALL - .5) * .125, inner * .020, smooth(.12, .7, t));
    return [mix(-.04, 1.04, t) * w, (.5 + first + second + third + width) * h];
  },
  /* Venture Building: layers grow around one idea. */
  build(g, m, t, w, h, state) {
    const layer = [0, 2, 1, 3][g] * (PER + 3.5) + m + 2;
    const cx = w * state.focus;
    const r = layer / (RIBBONS * (PER + 3.5)) * Math.min(w * .5, h * .96);
    /* Outside the arch the strands run below the canvas to its edges, so nothing ends in mid-air while morphing. */
    const side = .18;
    if (t < side || t > 1 - side) {
      const right = t > .5;
      const foot = cx + (right ? r : -r);
      const s = (right ? 1 - t : t) / side;
      return [mix(foot, (right ? 1.04 : -.04) * w, (1 - s) ** 2), h * (1.3 - .3 * s * s)];
    }
    const a = Math.PI * (t - side) / (1 - 2 * side);
    return [cx - r * Math.cos(a), h - r * Math.sin(a)];
  },
  /* Approach: understand (curls), structure (ribbons), deliver (one direction), left to right. */
  approach(g, m, t, w, h) {
    const u = m / (PER - 1) - .5;
    const curl = CURLS[g];
    const a = TAU * (curl.f * (t - .19) + curl.a + u * curl.k);
    const envelope = smooth(0, .12, t) * (1 - smooth(.235, .385, t));
    const reach = Math.min(w * .105, h * .5) * curl.r;
    const lift = Math.min(h * .38, reach * 1.25) * curl.s;
    const ribbon = .5 + (g - 1.5) * .235 + u * .15 + Math.sin(TAU * (t * 1.6 + g * .21)) * .05 * (1 - smooth(.45, .72, t));
    const straight = .5 + ((g * PER + m + .5) / ALL - .5) * .62;
    const y = mix(mix(.52 + u * .22, ribbon, smooth(.19, .47, t)), straight, smooth(.58, .82, t));
    return [mix(-.03, 1.03, t) * w + envelope * reach * Math.sin(a), y * h + envelope * lift * Math.cos(a)];
  },
};

class Field {
  static slow = false;
  constructor(canvas) {
    this.canvas = canvas;
    this.context = canvas.getContext('2d');
    this.kinds = canvas.dataset.field.split(' ');
    this.state = { order: 0, drift: 0, px: 0, py: 0, reveal: 1, thread: 1, morph: 0, focus: .5, cx: .66, cy: .34, rx: 0, ry: 0, base: 0, radius: 36, spread: 18, columns: [0, 0, 0, 0] };
    this.queued = false;
    this.near = false;
    this.readColours();
    new ResizeObserver(() => this.resize()).observe(canvas);
    /* Nothing is drawn until the canvas is less than half a screen away. */
    new IntersectionObserver(entries => {
      this.near = entries[entries.length - 1].isIntersecting;
      if (this.near && this.stale) this.draw();
    }, { rootMargin: '50% 0px' }).observe(canvas);
  }
  readColours() {
    const style = getComputedStyle(this.canvas);
    this.line = style.color;
    this.thread = style.getPropertyValue('--thread').trim() || '#ff5230';
    this.alpha = parseFloat(style.getPropertyValue('--strand')) || .4;
    this.glow = style.getPropertyValue('--glow').trim() === '1';
  }
  resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.w = w; this.h = h;
    this.layer = null;
    this.ratio = Math.min(window.devicePixelRatio || 1, w * h > 1.6e6 ? 1.5 : 2);
    if (this.onresize) this.onresize(w, h);
    this.draw();
  }
  request() {
    if (this.queued) return;
    this.queued = true;
    requestAnimationFrame(() => { this.queued = false; this.draw(true); });
  }
  point(g, m, t) {
    const { kinds, state, w, h } = this;
    if (kinds.length === 1) return FORMATIONS[kinds[0]](g, m, t, w, h, state);
    /* Strands change formation one after the other, not all at once. */
    const last = kinds.length - 1;
    const index = Math.min(last - 1, Math.floor(state.morph));
    const delay = (g * PER + m) / ALL * .35;
    const e = smooth(delay, delay + .65, state.morph - index);
    const from = FORMATIONS[kinds[index]](g, m, t, w, h, state);
    if (e <= 0) return from;
    const to = FORMATIONS[kinds[index + 1]](g, m, t, w, h, state);
    return [mix(from[0], to[0], e), mix(from[1], to[1], e)];
  }
  trace(c, g, m, steps, share) {
    const end = steps * share;
    c.beginPath();
    for (let i = 0; ; i++) {
      const [x, y] = this.point(g, m, Math.min(i, end) / steps);
      if (i) c.lineTo(x, y); else c.moveTo(x, y);
      if (i >= end) return;
    }
  }
  /* All strands except the thread. */
  strands(c, steps, limit, hair = 1) {
    c.save();
    c.beginPath();
    c.rect(0, 0, this.w, limit);
    c.clip();
    c.lineJoin = c.lineCap = 'round';
    c.lineWidth = hair;
    c.strokeStyle = this.line;
    if (this.glow) c.globalCompositeOperation = 'lighter';
    /* In order, the hero's strands lie on top of each other and become the faint column lines below. */
    const alpha = this.alpha * (1 - .955 * smooth(.4, 1, this.state.order));
    for (let g = 0; g < RIBBONS; g++) {
      for (let m = 0; m < PER; m++) {
        if (g === RED.g && m === RED.m) continue;
        c.globalAlpha = alpha * (.62 + .38 * Math.sin(m * .5 + g) ** 2);
        this.trace(c, g, m, steps, this.state.reveal);
        c.stroke();
      }
    }
    if (this.fade) {
      /* Dim the strands towards the headline and let them settle as faint column lines. */
      const mask = c.createLinearGradient(...this.fade.axis);
      this.fade.stops.forEach(([stop, a]) => mask.addColorStop(stop, `rgba(0,0,0,${a})`));
      c.globalAlpha = 1;
      c.globalCompositeOperation = 'destination-in';
      c.fillStyle = mask;
      c.fillRect(0, 0, this.w, limit);
    }
    c.restore();
  }
  /* On slow devices (see play() in main.js) a moving picture is drawn in single resolution
     and sharpened as soon as it rests. */
  draw(moving = false) {
    const { canvas, context: c, w, h, state } = this;
    this.stale = !this.near;
    if (!w || this.stale) return;
    const coarse = moving && Field.slow;
    const ratio = coarse ? 1 : this.ratio;
    clearTimeout(this.rest);
    if (coarse) this.rest = setTimeout(() => this.draw(), 160);
    const width = Math.round(w * ratio), height = Math.round(h * ratio);
    if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; }
    const steps = { hero: PER < 13 ? 110 : 150, approach: PER < 13 ? 180 : 240 }[this.kinds[0]] || 84;
    /* Below `limit` only the thread is visible: strands there are neither drawn nor masked. */
    const limit = Math.min(h, this.limit || h);
    /* Strokes of exactly one pixel can show dots at their joints when the graphics card draws them. */
    const hair = coarse || ratio > 1 ? 1 : 1.05;
    c.setTransform(ratio, 0, 0, ratio, 0, 0);
    c.clearRect(0, 0, w, h);
    if (this.hold) {
      /* The strands stand still and only the thread moves: keep them as a picture. */
      if (!this.layer) {
        this.layer = Object.assign(document.createElement('canvas'), { width, height: Math.ceil(limit * ratio) });
        const layer = this.layer.getContext('2d');
        layer.setTransform(ratio, 0, 0, ratio, 0, 0);
        this.strands(layer, steps, limit, hair);
      }
      c.globalAlpha = this.hold;
      c.drawImage(this.layer, 0, 0, this.layer.width / ratio, this.layer.height / ratio);
      c.globalAlpha = 1;
    } else {
      this.layer = null;
      this.strands(c, steps, limit, hair);
    }
    c.lineJoin = c.lineCap = 'round';
    c.lineWidth = w < 700 ? 2 : 2.5;
    c.strokeStyle = this.thread;
    this.trace(c, RED.g, RED.m, steps, Math.min(state.reveal, state.thread));
    c.stroke();
  }
}
