#!/usr/bin/env node
/* Regenerates every raster image in src/static from its source, in Chromium:
   portraits, avatars, vCard photos, icons and the preview images for shared links.

     npm install --no-save playwright && npx playwright install chromium
     node tools/make_images.cjs

   Texts come from src/content.py, the drawings from src/static/lines.js, so the
   previews always match the site. Run it after changing headlines, names or portraits. */
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..');
const STATIC = path.join(ROOT, 'src/static');
const ORIGINALS = path.join(ROOT, 'src/originals');
const read = (...parts) => fs.readFileSync(path.join(...parts));
const dataUrl = (type, buffer) => `data:${type};base64,${buffer.toString('base64')}`;

/* Portraits: same face size and eye line for both partners. [x, y, width, height] in the original. */
const PORTRAITS = { 'dominik-lerch': [65, 0, 800, 1000], 'gianluca-graf': [0, 45, 960, 1200] };
/* Face centre as a share of the original's width and height. */
const FACES = { 'dominik-lerch': [.484, .245], 'gianluca-graf': [.487, .342] };
const FACE_SCALE = { 'dominik-lerch': .833, 'gianluca-graf': 1 };

/* The mark: one thread, one loop, then straight on. */
const ICON = (inset = 0) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-inset} ${-inset} ${32 + 2 * inset} ${32 + 2 * inset}"><path fill="#0a1236" d="M${-inset} ${-inset}h${32 + 2 * inset}v${32 + 2 * inset}h${-32 - 2 * inset}z"/><path fill="none" stroke="#ff5230" stroke-width="3.2" d="M2 22.500H11C22 22.500 24 7.500 16 7.500S10 22.500 21 22.500H30"/></svg>`.replace(/\.500/g, '.5');

const CONTENT = JSON.parse(execFileSync('python3', ['-c', `
import json, sys
sys.path.insert(0, ${JSON.stringify(ROOT)})
from src.content import LANGS, SERVICE_IDS, SITE
print(json.dumps([{
    "lang": L["lang"], "a": L["home"]["h1_a"], "b": L["home"]["h1_b"], "place": SITE["city"][L["lang"]],
    "services": [{"id": s, "name": L["services"][s]["name"], "text": L["services"][s]["tagline"]} for s in SERVICE_IDS],
    "people": [{"id": p["id"], "image": p["image"], "name": p["name"], "text": L["people"][p["id"]]["role"]} for p in SITE["people"]],
} for L in LANGS]))`], { cwd: ROOT, encoding: 'utf8' }));

const FORMATION = { 'complex-services': 'converge', 'strategic-advisory': 'branch', 'venture-building': 'build' };
const escape = text => text.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const lockup = name => { const [first, ...rest] = name.split(' '); return `${escape(first)} <em>${escape(rest.join(' '))}</em>`; };

const STYLE = `
@font-face { font-family: G; src: url(${dataUrl('font/woff2', read(STATIC, 'assets/gl-sans.woff2'))}); font-weight: 400 700; font-stretch: 75% 125%; }
* { margin: 0; box-sizing: border-box; }
body { position: relative; width: 1200px; height: 630px; overflow: hidden; background: #0a1236; color: #f3f5fd; font: 400 30px/1.3 G; }
canvas { position: absolute; left: 0; top: 0; width: 1200px; color: #96aceb; --strand: .5; --glow: 1; --thread: #ff5230; }
.brand { position: absolute; left: 64px; top: 52px; display: flex; align-items: center; gap: 18px; font: 550 38px/1 G; font-stretch: 78%; letter-spacing: -.01em; }
.brand svg { width: 62px; height: 41px; }
em { font-style: normal; font-stretch: 116%; letter-spacing: -.038em; }
h1 { font-weight: 550; font-stretch: 78%; letter-spacing: -.018em; line-height: .98; white-space: nowrap; }
.text { position: absolute; left: 64px; bottom: 52px; }
p { margin-top: 18px; color: #b3bee4; }
img { position: absolute; right: 64px; bottom: 0; height: 566px; }`;
const BRAND = `<div class="brand"><svg viewBox="0 0 41 27" fill="none" stroke="#ff5230" stroke-width="2.6"><path d="M2 23H14C29 23 31 4 20.5 4S12 23 27 23H39"/></svg><span>GL <em>Ventures</em></span></div>`;

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  const write = (name, buffer) => { fs.writeFileSync(name, buffer); console.log(path.relative(ROOT, name), Math.round(buffer.length / 1024) + ' KB'); };

  /* Crop and scale in several halving steps, which keeps fine detail clean. */
  const crop = async (person, box, width, height, type, quality) => Buffer.from(await page.evaluate(async ([src, [x, y, w, h], W, H, type, quality]) => {
    const image = new Image(); image.src = src; await image.decode();
    let canvas = Object.assign(document.createElement('canvas'), { width: Math.round(w), height: Math.round(h) });
    canvas.getContext('2d').drawImage(image, x, y, w, h, 0, 0, canvas.width, canvas.height);
    while (canvas.width / 2 > W) {
      const half = Object.assign(document.createElement('canvas'), { width: Math.round(canvas.width / 2), height: Math.round(canvas.height / 2) });
      const context = half.getContext('2d'); context.imageSmoothingQuality = 'high';
      context.drawImage(canvas, 0, 0, half.width, half.height); canvas = half;
    }
    const out = Object.assign(document.createElement('canvas'), { width: W, height: H });
    const context = out.getContext('2d'); context.imageSmoothingQuality = 'high';
    context.drawImage(canvas, 0, 0, W, H);
    return out.toDataURL(type, quality).split(',')[1];
  }, [dataUrl('image/webp', read(ORIGINALS, person + '.webp')), box, width, height, type, quality]), 'base64');

  for (const person of Object.keys(PORTRAITS)) {
    const [w, h] = await page.evaluate(async src => { const i = new Image(); i.src = src; await i.decode(); return [i.width, i.height]; }, dataUrl('image/webp', read(ORIGINALS, person + '.webp')));
    const face = share => { const s = w * share * FACE_SCALE[person]; return [FACES[person][0] * w - s / 2, FACES[person][1] * h - s / 2, s, s]; };
    write(path.join(STATIC, `assets/${person}-portrait.webp`), await crop(person, PORTRAITS[person], 800, 1000, 'image/webp', .84));
    write(path.join(STATIC, `assets/${person}-portrait-480.webp`), await crop(person, PORTRAITS[person], 480, 600, 'image/webp', .82));
    write(path.join(STATIC, `assets/${person}-avatar.webp`), await crop(person, face(.56), 160, 160, 'image/webp', .86));
    write(path.join(ORIGINALS, `${person}-vcard.jpg`), await crop(person, face(.66), 240, 240, 'image/jpeg', .82));
  }

  /* Icons */
  fs.writeFileSync(path.join(STATIC, 'favicon.svg'), ICON() + '\n');
  const icon = async (size, inset) => {
    await page.setViewportSize({ width: size, height: size });
    await page.setContent(`<style>*{margin:0}svg{display:block;width:${size}px;height:${size}px}</style>${ICON(inset)}`);
    return page.screenshot();
  };
  write(path.join(STATIC, 'apple-touch-icon.png'), await icon(180, 4));
  write(path.join(STATIC, 'assets/logo-512.png'), await icon(512, 4));
  const sizes = [16, 32, 48];
  const images = [];
  for (const size of sizes) images.push(await icon(size, 0));
  const head = Buffer.alloc(6 + 16 * sizes.length);
  head.writeUInt16LE(1, 2); head.writeUInt16LE(sizes.length, 4);
  let offset = head.length;
  sizes.forEach((size, i) => {
    const at = 6 + 16 * i;
    head.writeUInt8(size, at); head.writeUInt8(size, at + 1); head.writeUInt16LE(1, at + 4); head.writeUInt16LE(32, at + 6);
    head.writeUInt32LE(images[i].length, at + 8); head.writeUInt32LE(offset, at + 12);
    offset += images[i].length;
  });
  write(path.join(STATIC, 'favicon.ico'), Buffer.concat([head, ...images]));

  /* Preview images for shared links, 1200 x 630 */
  await page.setViewportSize({ width: 1200, height: 630 });
  const preview = async (name, body, setup, argument) => {
    await page.setContent(`<!doctype html><style>${STYLE}</style><body>${body}</body>`);
    await page.addScriptTag({ content: read(STATIC, 'lines.js').toString() });
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(setup, argument);
    await page.waitForTimeout(150);
    write(path.join(STATIC, 'assets', name), await page.screenshot({ type: 'jpeg', quality: 86 }));
  };
  for (const { lang, a, b, place, services, people } of CONTENT) {
    await preview(`og-home-${lang}.jpg`, `<canvas data-field="hero" style="height:630px"></canvas>${BRAND}
      <div class="text" style="bottom:150px"><h1 style="font-size:104px">${escape(a)}<br><em>${escape(b)}</em></h1></div>
      <p style="position:absolute;left:424px;bottom:46px;margin:0">gl-ventures.at</p><p style="position:absolute;left:64px;bottom:46px;margin:0">${escape(place)}</p>`, () => {
      const field = new Field(document.querySelector('canvas'));
      field.onresize = (w, h) => {
        Object.assign(field.state, { columns: [40, 400, 760, 1160], cx: .72, cy: .36, rx: 262, ry: 205, base: 508, radius: 30, spread: 16 });
        field.fade = { axis: [w * .72, h * .3, w * .36, h * .86], stops: [[0, 1], [.35, .9], [.8, .34], [1, .3]] };
      };
    });
    for (const { id, name, text } of services) {
      await preview(`og-${id}-${lang}.jpg`, `<canvas data-field="${FORMATION[id]}" style="top:40px;height:320px"></canvas>${BRAND}
        <div class="text"><h1 style="font-size:124px">${lockup(name)}</h1><p>${escape(text)}</p></div>`, () => {
        const field = new Field(document.querySelector('canvas'));
        field.state.focus = .68;
      });
    }
    for (const { id, image, name, text } of people) {
      const [first, last] = name.split(' ');
      await preview(`og-${id}-${lang}.jpg`, `<img src="${dataUrl('image/webp', read(STATIC, `assets/${image}-portrait.webp`))}">${BRAND}
        <div class="text"><h1 style="font-size:124px">${escape(first)}<br><em>${escape(last)}</em></h1><p>${text.split(' · ').map(escape).join('<br>')}</p></div>`, () => {});
    }
  }
  await browser.close();
}

main().catch(error => { console.error(error); process.exit(1); });
