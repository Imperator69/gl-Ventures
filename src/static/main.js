/* Progressive enhancement: all content and navigation work without JavaScript. */
const root = document.documentElement;
const header = document.getElementById('header');
const menuButton = header.querySelector('.menu-toggle');
const nav = document.getElementById('main-nav');
const still = window.matchMedia('(prefers-reduced-motion: reduce)');
const wide = window.matchMedia('(min-width: 60rem)');
root.classList.add('js');

/* Menu (full screen on small screens) */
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

/* Keep the visitor in the same section when switching language. */
function syncLanguageLink() {
  const link = document.querySelector('.lang-link');
  if (!link) return;
  const url = new URL(link.href);
  url.hash = window.location.hash;
  link.href = url.pathname + url.hash;
}
window.addEventListener('hashchange', syncLanguageLink);
syncLanguageLink();

/* Accordion behaviour for browsers without <details name>. */
document.querySelectorAll('.faq details').forEach(detail => {
  detail.addEventListener('toggle', () => {
    if (!detail.open) return;
    detail.parentElement.querySelectorAll('details').forEach(other => { if (other !== detail) other.open = false; });
  });
});

/* Google Analytics, only with consent. The tag ID comes from <html data-gtag>; without
   one this whole block is inert. Nothing is requested from Google before "accept". */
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

  /* Which contact option gets used: phone, email, saved contact or LinkedIn. */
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

/* Line drawings */
const fields = [...document.querySelectorAll('canvas.field')].map(canvas => new Field(canvas));
const fieldOf = selector => fields.find(field => field.canvas.matches(selector));
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
  fields.forEach(field => { field.readColours(); field.request(); });
});

/* Runs once, for less than five seconds; afterwards drawings only react to scrolling and the
   pointer. A device that cannot keep up draws more coarsely, or goes straight to the end. */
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
  /* Text and pictures first, then the drawing. */
  const begin = () => setTimeout(requestAnimationFrame, 120, frame);
  if (document.readyState === 'complete') begin(); else window.addEventListener('load', begin, { once: true });
}

/* Hero: the tangle hangs above the headline; its four ribbons run out into the column lines of the page. */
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
      /* The ribbons run through the gap between headline and text row. */
      const gap = grid.top - heading.bottom;
      Object.assign(hero.state, {
        columns: [0, 1, 2, 3].map(i => left + grid.width * i / 3),
        cx: .72, cy: Math.min(.35, (top + heading.height * .3) / h), rx: w * .21, ry: h * .32,
        base: heading.bottom - origin.top + gap * .5, radius: Math.min(36, gap * .7), spread: Math.min(18, gap * .32),
      });
      hero.fade = { axis: [w * .72, h * .3, w * .36, h * .86], stops: [[0, 1], [.35, .9], [.8, .34], [1, .3]] };
      hero.limit = h;
    } else {
      /* Small screens: the tangle hangs above the text, only the thread continues beside it. */
      Object.assign(hero.state, {
        columns: [w * .4, left / 2, w * .7, w - left / 2],
        cx: .56, cy: top / h * .46, rx: w * .37, ry: top * .42,
        base: top - 20, radius: 18, spread: 10,
      });
      hero.fade = { axis: [0, 0, 0, top - 6], stops: [[0, 1], [clamp(1 - 38 / top, .1, .9), .9], [1, 0]] };
      hero.limit = top - 6;
    }
  };
  /* On the 404 page the thread is torn. */
  const end = box.classList.contains('notfound') ? .7 : 1;
  if (wide.matches) {
    hero.state.thread = end;
    play(hero, 4.6, t => {
      hero.state.reveal = 1 - (1 - Math.min(1, t * 1.7)) ** 3;
      hero.state.drift = -.2 * (1 - t) ** 3;
    });
  } else {
    /* Phones: the tangle stands still, the thread finds its way through it to the headline. */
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

/* Subpages: the drawing of the service grows in once. */
fields.filter(field => field.canvas.matches('.page-field')).forEach(field => {
  const place = () => { field.state.focus = wide.matches ? .66 : .5; };
  place();
  field.onresize = place;
  play(field, 1.8, t => { field.state.reveal = 1 - (1 - t) ** 3; });
});

/* The thread leaves the hero on the first column line and underlines "roten Faden". */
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

/* Services: on large screens the section pins, and the same strands regroup from one
   service to the next while scrolling. Elsewhere it stays a list, each with its own drawing. */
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
/* The drawing fills the space above the text, whatever its height. */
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
  /* While pinned, links to a single service scroll to its position in the sequence. */
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href*="#"]');
    if (!pinned || !link || link.pathname !== window.location.pathname) return;
    const index = panels.findIndex(panel => '#' + panel.id === link.hash);
    if (index < 0) return;
    event.preventDefault();
    goToPanel(index);
    history.replaceState(null, '', link.hash);
  });
  /* Keyboard focus inside a hidden service brings it on screen. */
  panels.forEach((panel, index) => panel.addEventListener('focusin', () => {
    if (pinned && !panel.classList.contains('is-active')) goToPanel(index, 'instant');
  }));
  const initial = panels.findIndex(panel => '#' + panel.id === window.location.hash);
  if (pinned && initial >= 0) window.addEventListener('load', () => goToPanel(initial, 'instant'));
}

/* One scroll handler */
const approach = fieldOf('.approach-field');
const quick = document.querySelector('.quick-contact');
const contact = document.getElementById('contact');
const spyLinks = [...nav.querySelectorAll('a[href^="#"]')]
  .map(link => ({ link, section: document.querySelector(link.getAttribute('href')) }))
  .filter(item => item.section);
/* On subpages the menu marks the current page until a section of its own comes into view. */
const pageLink = nav.querySelector('.active');
let activeLink = pageLink;
let ticking = false;

/* 0 when a line of the page is at `from` (share of the screen height), 1 when it has reached `to`. */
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
  /* Mark the section that crosses the middle of the screen; only touch the DOM when it changes. */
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
