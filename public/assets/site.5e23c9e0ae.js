{
const TAU = Math.PI * 2;
const RIBBONS = 4;
const PER = window.matchMedia('(max-width: 40rem)').matches ? 9 : 13;
const ALL = RIBBONS * PER;
const RED = { g: 1, m: (PER - 1) / 2 };
const mix = (a, b, t) => a + (b - a) * t;
const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const smooth = (a, b, t) => { const x = clamp((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const TANGLE = [
{ f: 1.541, a: .448, b: 5.356, c: 4.208, h: .232, k: .184, s: -1, q: 1.062 },
{ f: 1.779, a: .472, b: 1.57, c: 5.542, h: .404, k: .149, s: -1, q: .951 },
{ f: 1.618, a: .611, b: .024, c: 2.958, h: .431, k: .108, s: 1, q: .528 },
{ f: 1.24, a: .062, b: 1.167, c: 4.923, h: .339, k: .104, s: -1, q: 1.258 },
];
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
function rail(s, u, from, column, h, state) {
const { base, spread } = state;
const way = Math.sign(column - from) || 1;
const radius = Math.max(.01, Math.min(state.radius, Math.abs(column - from)));
const flat = Math.abs(column - from) - radius;
const bend = radius * Math.PI / 2;
const total = flat + bend + h * 1.02 - base - radius;
const d = s < 0 ? s * Math.abs(column - from) * .6 : s < .33 ? s / .33 * flat : s < .67 ? flat + (s - .33) / .34 * bend : mix(flat + bend, total, (s - .67) / .33);
const v = u * spread * (1 - smooth(flat, total, d));
if (d <= flat) return [from + way * d, base - v];
if (d >= flat + bend) return [column + way * v, base + radius + d - flat - bend];
const a = (d - flat) / radius;
return [column - way * radius + way * (radius + v) * Math.sin(a), base + radius - (radius + v) * Math.cos(a)];
}
const FORMATIONS = {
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
const soft = base - 40;
if (y > soft) y = base - 40 * Math.exp((soft - y) / 40);
const [railX, railY] = rail((t - .74) / .26, u * (1 - straight), mix(cx, column, straight), column, h, state);
const settle = smooth(.42, .74, t);
return [mix(mix(x, column, straight), railX, settle), mix(y, railY, settle)];
},
converge(g, m, t, w, h) {
const order = [3, 2, 0, 1][g];
const source = (order * PER + m) / (ALL - 1);
const rank = g * PER + m - (RED.g * PER + RED.m);
const s = smooth(.06, .66, t + (m / PER - .5) * .08);
const wave = Math.sin(TAU * (t * 1.1 + g * .27)) * .07 * (1 - s);
return [mix(-.04, 1.04, t) * w, (mix(.02 + .96 * source, .55 + rank / ALL * .354, s) + wave) * h];
},
branch(g, m, t, w, h) {
const bucket = Math.floor(m / PER * 3) - 1;
const inner = (m - (bucket + 1) * PER / 3) / (PER / 3) - .5;
const first = (g < 2 ? -1 : 1) * .235 * smooth(.12, .40, t);
const second = (g % 2 ? 1 : -1) * .118 * smooth(.38, .62, t);
const third = bucket * .040 * smooth(.60, .82, t);
const width = mix(((g * PER + m + .5) / ALL - .5) * .125, inner * .020, smooth(.12, .7, t));
return [mix(-.04, 1.04, t) * w, (.5 + first + second + third + width) * h];
},
build(g, m, t, w, h, state) {
const layer = [0, 2, 1, 3][g] * (PER + 3.5) + m + 2;
const cx = w * state.focus;
const r = layer / (RIBBONS * (PER + 3.5)) * Math.min(w * .5, h * .96);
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
strands(c, steps, limit, hair = 1) {
c.save();
c.beginPath();
c.rect(0, 0, this.w, limit);
c.clip();
c.lineJoin = c.lineCap = 'round';
c.lineWidth = hair;
c.strokeStyle = this.line;
if (this.glow) c.globalCompositeOperation = 'lighter';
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
const mask = c.createLinearGradient(...this.fade.axis);
this.fade.stops.forEach(([stop, a]) => mask.addColorStop(stop, `rgba(0,0,0,${a})`));
c.globalAlpha = 1;
c.globalCompositeOperation = 'destination-in';
c.fillStyle = mask;
c.fillRect(0, 0, this.w, limit);
}
c.restore();
}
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
const limit = Math.min(h, this.limit || h);
const hair = coarse || ratio > 1 ? 1 : 1.05;
c.setTransform(ratio, 0, 0, ratio, 0, 0);
c.clearRect(0, 0, w, h);
if (this.hold) {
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
const root = document.documentElement;
const header = document.getElementById('header');
const menuButton = header.querySelector('.menu-toggle');
const nav = document.getElementById('main-nav');
const still = window.matchMedia('(prefers-reduced-motion: reduce)');
const wide = window.matchMedia('(min-width: 60rem)');
root.classList.add('js');
function setMenu(open) {
menuButton.setAttribute('aria-expanded', String(open));
menuButton.setAttribute('aria-label', open ? menuButton.dataset.closeLabel : menuButton.dataset.openLabel);
header.classList.toggle('menu-open', open);
root.classList.toggle('menu-locked', open);
}
menuButton.addEventListener('click', () => setMenu(menuButton.getAttribute('aria-expanded') !== 'true'));
nav.addEventListener('click', event => { if (event.target.closest('a')) setMenu(false); });
document.addEventListener('keydown', event => {
if (event.key === 'Escape' && header.classList.contains('menu-open')) { setMenu(false); menuButton.focus(); }
});
wide.addEventListener('change', event => { if (event.matches) setMenu(false); });
function syncLanguageLink() {
const link = document.querySelector('.lang-link');
if (!link) return;
const url = new URL(link.href);
url.hash = window.location.hash;
link.href = url.pathname + url.hash;
}
window.addEventListener('hashchange', syncLanguageLink);
syncLanguageLink();
document.querySelectorAll('.faq details').forEach(detail => {
detail.addEventListener('toggle', () => {
if (!detail.open) return;
detail.parentElement.querySelectorAll('details').forEach(other => { if (other !== detail) other.open = false; });
});
});
const tagId = root.dataset.gtag;
const consentBox = document.getElementById('consent');
if (tagId && consentBox) {
const KEY = 'glv-consent';
const stored = () => { try { return localStorage.getItem(KEY); } catch (error) { return null; } };
const store = value => { try { localStorage.setItem(KEY, value); } catch (error) { /* private mode */ } };
let loaded = false;
function loadTag() {
window['ga-disable-' + tagId] = false;
if (loaded) return;
loaded = true;
window.dataLayer = window.dataLayer || [];
window.gtag = function gtag() { window.dataLayer.push(arguments); };
window.gtag('consent', 'default', { analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
window.gtag('js', new Date());
window.gtag('config', tagId);
const script = document.createElement('script');
script.async = true;
script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(tagId);
document.head.appendChild(script);
}
function unloadTag() {
window['ga-disable-' + tagId] = true;
if (window.gtag) window.gtag('consent', 'update', { analytics_storage: 'denied' });
const hosts = [location.hostname, '.' + location.hostname, '.' + location.hostname.split('.').slice(-2).join('.')];
document.cookie.split(';').map(cookie => cookie.split('=')[0].trim()).filter(name => name.startsWith('_ga')).forEach(name => {
document.cookie = `${name}=; Max-Age=0; path=/`;
hosts.forEach(host => { document.cookie = `${name}=; Max-Age=0; path=/; domain=${host}`; });
});
}
function showConsent(show) {
consentBox.hidden = !show;
root.classList.toggle('consent-open', show);
}
consentBox.addEventListener('click', event => {
const choice = event.target.closest('[data-consent]');
if (!choice) return;
store(choice.dataset.consent);
if (choice.dataset.consent === 'granted') loadTag(); else unloadTag();
showConsent(false);
});
document.querySelectorAll('[data-consent-open]').forEach(button => button.addEventListener('click', () => {
showConsent(true);
consentBox.querySelector('button').focus();
}));
if (stored() === 'granted') loadTag();
else if (stored() !== 'denied') showConsent(true);
document.addEventListener('click', event => {
const link = event.target.closest('a[href]');
if (!link || !window.gtag) return;
const href = link.getAttribute('href');
const method = href.startsWith('tel:') ? 'phone' : href.startsWith('mailto:') ? 'email'
: href.endsWith('.vcf') ? 'vcard' : href.includes('linkedin.com') ? 'linkedin' : null;
if (!method) return;
const card = link.closest('.contact-person, .person');
window.gtag('event', 'contact_click', { method, contact: card ? card.id.replace('contact-', '') : 'other' });
});
}
const fields = [...document.querySelectorAll('canvas.field')].map(canvas => new Field(canvas));
const fieldOf = selector => fields.find(field => field.canvas.matches(selector));
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
fields.forEach(field => { field.readColours(); field.request(); });
});
function play(field, seconds, step) {
if (still.matches) { step(1); field.request(); return; }
step(0);
let start = 0, last = 0, late = 0;
const frame = now => {
if (!start) start = last = now;
late = now - last > 40 ? late + 1 : 0;
last = now;
if (late > 1) Field.slow = true;
const t = late > 8 ? 1 : clamp((now - start) / (seconds * 1000), 0, 1);
step(t);
field.draw(t < 1);
if (t < 1) requestAnimationFrame(frame);
};
const begin = () => setTimeout(requestAnimationFrame, 120, frame);
if (document.readyState === 'complete') begin(); else window.addEventListener('load', begin, { once: true });
}
const hero = fieldOf('.hero-field');
if (hero) {
const box = hero.canvas.parentElement;
const lanes = box.querySelector('.grid');
const title = box.querySelector('h1');
hero.onresize = (w, h) => {
const origin = hero.canvas.getBoundingClientRect();
const grid = lanes.getBoundingClientRect();
const heading = title.getBoundingClientRect();
const left = grid.left - origin.left;
const top = heading.top - origin.top;
if (wide.matches) {
const gap = grid.top - heading.bottom;
Object.assign(hero.state, {
columns: [0, 1, 2, 3].map(i => left + grid.width * i / 3),
cx: .72, cy: Math.min(.35, (top + heading.height * .3) / h), rx: w * .21, ry: h * .32,
base: heading.bottom - origin.top + gap * .5, radius: Math.min(36, gap * .7), spread: Math.min(18, gap * .32),
});
hero.fade = { axis: [w * .72, h * .3, w * .36, h * .86], stops: [[0, 1], [.35, .9], [.8, .34], [1, .3]] };
hero.limit = h;
} else {
Object.assign(hero.state, {
columns: [w * .4, left / 2, w * .7, w - left / 2],
cx: .56, cy: top / h * .46, rx: w * .37, ry: top * .42,
base: top - 20, radius: 18, spread: 10,
});
hero.fade = { axis: [0, 0, 0, top - 6], stops: [[0, 1], [clamp(1 - 38 / top, .1, .9), .9], [1, 0]] };
hero.limit = top - 6;
}
};
const end = box.classList.contains('notfound') ? .7 : 1;
if (wide.matches) {
hero.state.thread = end;
play(hero, 4.6, t => {
hero.state.reveal = 1 - (1 - Math.min(1, t * 1.7)) ** 3;
hero.state.drift = -.2 * (1 - t) ** 3;
});
} else {
play(hero, 2.8, t => {
const resting = hero.state.order < .001;
hero.hold = t < 1 && resting ? Math.max(.01, Math.min(1, t * 5)) : 0;
hero.state.thread = resting ? end * smooth(0, 1, t) : end;
});
}
if (window.matchMedia('(hover: hover) and (pointer: fine)').matches && !still.matches) {
let targetX = 0, targetY = 0, moving = false;
const follow = () => {
const { state } = hero;
state.px += (targetX - state.px) * .06;
state.py += (targetY - state.py) * .06;
hero.draw(true);
moving = Math.abs(targetX - state.px) + Math.abs(targetY - state.py) > .004;
if (moving) requestAnimationFrame(follow);
};
box.addEventListener('pointermove', event => {
targetX = event.clientX / window.innerWidth * 2 - 1;
targetY = event.clientY / window.innerHeight * 2 - 1;
if (!moving) { moving = true; requestAnimationFrame(follow); }
}, { passive: true });
}
}
fields.filter(field => field.canvas.matches('.page-field')).forEach(field => {
const place = () => { field.state.focus = wide.matches ? .66 : .5; };
place();
field.onresize = place;
play(field, 1.8, t => { field.state.reveal = 1 - (1 - t) ** 3; });
});
const threaded = document.querySelector('.threaded');
let thread = null;
if (threaded) {
const section = threaded.closest('section');
const NS = 'http://www.w3.org/2000/svg';
thread = document.createElementNS(NS, 'svg');
const path = document.createElementNS(NS, 'path');
thread.setAttribute('class', 'thread-line');
thread.setAttribute('aria-hidden', 'true');
path.setAttribute('pathLength', '1');
thread.append(path);
section.append(thread);
section.classList.add('has-thread');
new ResizeObserver(() => {
const box = section.getBoundingClientRect();
const grid = section.querySelector('.grid').getBoundingClientRect();
const text = threaded.getBoundingClientRect();
const x = wide.matches ? grid.left + grid.width / 3 : grid.left / 2;
const y = text.bottom - box.top;
const r = Math.min(wide.matches ? 36 : 18, y);
path.setAttribute('d', `M${x} 0V${y - r}Q${x} ${y} ${x + r} ${y}H${box.width}`);
}).observe(section);
}
const services = document.querySelector('.services');
const panels = services ? [...services.querySelectorAll('.service')] : [];
const tabs = services ? [...services.querySelectorAll('.services-tabs a')] : [];
const stage = fieldOf('.services-field');
const pinQuery = window.matchMedia('(min-width: 60rem) and (min-height: 41rem) and (prefers-reduced-motion: no-preference)');
let pinned = false;
function goToPanel(index, behavior = 'smooth') {
const top = services.getBoundingClientRect().top + window.scrollY;
const range = services.offsetHeight - window.innerHeight + header.offsetHeight;
window.scrollTo({ top: top - header.offsetHeight + range * ((index + .5) / panels.length), behavior });
}
function updateServices() {
if (!pinned) return;
const range = services.offsetHeight - window.innerHeight + header.offsetHeight;
const position = clamp((header.offsetHeight - services.getBoundingClientRect().top) / range, 0, 1) * panels.length;
const current = Math.min(panels.length - 1, Math.floor(position));
panels.forEach((panel, i) => panel.classList.toggle('is-active', i === current));
tabs.forEach((tab, i) => {
if (i === current) tab.setAttribute('aria-current', 'true'); else tab.removeAttribute('aria-current');
});
const morph = smooth(.62, 1.38, position) + smooth(1.62, 2.38, position);
if (stage && Math.abs(morph - stage.state.morph) > .0005) { stage.state.morph = morph; stage.request(); }
}
function fitStage() {
if (!stage) return;
stage.canvas.style.height = pinned ? Math.max(120, Math.min(...panels.map(panel => panel.offsetTop)) - 20) + 'px' : '';
}
function setPinned(on) {
pinned = on;
services.classList.toggle('is-pinned', on);
fitStage();
if (!on) {
panels.forEach(panel => panel.classList.remove('is-active'));
tabs.forEach(tab => tab.removeAttribute('aria-current'));
}
updateServices();
}
if (panels.length) {
setPinned(pinQuery.matches);
pinQuery.addEventListener('change', event => setPinned(event.matches));
new ResizeObserver(fitStage).observe(services.querySelector('.services-stage'));
document.addEventListener('click', event => {
const link = event.target.closest('a[href*="#"]');
if (!pinned || !link || link.pathname !== window.location.pathname) return;
const index = panels.findIndex(panel => '#' + panel.id === link.hash);
if (index < 0) return;
event.preventDefault();
goToPanel(index);
history.replaceState(null, '', link.hash);
});
panels.forEach((panel, index) => panel.addEventListener('focusin', () => {
if (pinned && !panel.classList.contains('is-active')) goToPanel(index, 'instant');
}));
const initial = panels.findIndex(panel => '#' + panel.id === window.location.hash);
if (pinned && initial >= 0) window.addEventListener('load', () => goToPanel(initial, 'instant'));
}
const approach = fieldOf('.approach-field');
const quick = document.querySelector('.quick-contact');
const contact = document.getElementById('contact');
const spyLinks = [...nav.querySelectorAll('a[href^="#"]')]
.map(link => ({ link, section: document.querySelector(link.getAttribute('href')) }))
.filter(item => item.section);
const pageLink = nav.querySelector('.active');
let activeLink = pageLink;
let ticking = false;
const travel = (y, from, to) => clamp((window.innerHeight * from - y) / (window.innerHeight * (from - to)), 0, 1);
function onScroll() {
ticking = false;
const y = window.scrollY;
const viewport = window.innerHeight;
if (!still.matches) {
if (hero && y < hero.canvas.offsetHeight) {
const order = smooth(.03, .78, y / hero.canvas.offsetHeight);
if (Math.abs(order - hero.state.order) > .0005) { hero.state.order = order; hero.request(); }
}
if (thread) thread.style.setProperty('--p', travel(threaded.getBoundingClientRect().bottom, 1.35, .5).toFixed(4));
if (approach) {
const reveal = travel(approach.canvas.getBoundingClientRect().top, .95, .42);
if (reveal !== approach.state.reveal) { approach.state.reveal = reveal; approach.request(); }
}
}
updateServices();
let current = pageLink;
for (const item of spyLinks) {
if (item.section.getBoundingClientRect().top <= viewport * .45) current = item.link;
}
if (current !== activeLink) {
if (activeLink) activeLink.classList.remove('active');
if (current) current.classList.add('active');
activeLink = current;
}
if (quick) {
const atContact = contact && contact.getBoundingClientRect().top < viewport * .85;
quick.classList.toggle('show', y > viewport * .6 && !atContact);
}
}
function requestTick() {
if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
}
window.addEventListener('scroll', requestTick, { passive: true });
window.addEventListener('resize', requestTick);
onScroll();
}
