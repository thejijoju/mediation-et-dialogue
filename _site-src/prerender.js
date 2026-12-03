#!/usr/bin/env node
/* Writes a static, script-free copy of the home page into index.html (French)
   and en/index.html (English), together with their SEO tags and structured data.

   The live page is drawn by JavaScript. Crawlers that do not run JavaScript
   (most AI assistants) would otherwise see nothing. This script opens the page
   in a real browser, captures what it draws in each language, and stores that
   HTML inside <div id="prerender">. Run it after any change to index.html:

       node _site-src/prerender.js
*/
const fs = require('fs'), path = require('path'), http = require('http');
const ROOT = path.resolve(__dirname, '..');
const ORG = JSON.parse(fs.readFileSync(path.join(__dirname, 'org.json'), 'utf8'));
const SITE = ORG.site, ORG_ID = SITE + '/#cabinet';
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require('/opt/node22/lib/node_modules/playwright')); }

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const MIME = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.ico': 'image/x-icon' };

function serve() {
  const server = http.createServer((req, res) => {
    let p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
    if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, 'index.html');
    if (!fs.existsSync(p)) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
    fs.createReadStream(p).pipe(res);
  });
  return new Promise((resolve) => server.listen(0, () => resolve(server)));
}

function seoBlock(lang, services) {
  const h = ORG.home[lang], url = SITE + h.url;
  const org = {
    '@type': 'ProfessionalService', '@id': ORG_ID, name: ORG.name, alternateName: ORG.alternateName,
    description: ORG.description[lang], url: SITE + '/', logo: SITE + '/logo.jpeg', image: SITE + '/hero-window.jpg',
    telephone: ORG.telephone, address: { '@type': 'PostalAddress', ...ORG.address },
    areaServed: ORG.areaServed.map((name) => ({ '@type': 'AdministrativeArea', name })),
    knowsLanguage: ORG.languages, founder: { '@type': 'Person', name: ORG.founder },
    hasOfferCatalog: { '@type': 'OfferCatalog', name: h.catalog,
      itemListElement: services.map((s) => ({ '@type': 'Offer', itemOffered: { '@type': 'Service', name: s.name, description: s.description } })) },
  };
  const ld = { '@context': 'https://schema.org', '@graph': [org,
    { '@type': 'WebSite', '@id': SITE + '/#website', url: SITE + '/', name: ORG.name, inLanguage: ORG.languages, publisher: { '@id': ORG_ID } },
    { '@type': 'WebPage', '@id': url + '#webpage', url, name: h.title, description: h.description, inLanguage: lang,
      isPartOf: { '@id': SITE + '/#website' }, about: { '@id': ORG_ID } }] };
  return `
<title>${esc(h.title)}</title>
<meta name="description" content="${esc(h.description)}">
<link rel="canonical" href="${url}">
<link rel="alternate" hreflang="fr" href="${SITE}/">
<link rel="alternate" hreflang="en" href="${SITE}/en/">
<link rel="alternate" hreflang="x-default" href="${SITE}/">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="${esc(ORG.name)}">
<meta property="og:locale" content="${h.locale}">
<meta property="og:title" content="${esc(h.title)}">
<meta property="og:description" content="${esc(h.description)}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${SITE}/hero-window.jpg">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
${JSON.stringify(ld, null, 1)}
</script>
`;
}

async function capture(browser, port, lang) {
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(`http://localhost:${port}/?lang=${lang}`, { waitUntil: 'networkidle' });
  await page.waitForSelector('#dc-root h1');
  await page.waitForTimeout(500);
  if (errors.length) throw new Error('page errors: ' + errors.join(' | '));
  const out = await page.evaluate(() => {
    const root = document.getElementById('dc-root').cloneNode(true);
    // Without JavaScript the language buttons cannot work: FR and EN become plain links.
    for (const b of root.querySelectorAll('button.lang-btn')) {
      const code = b.textContent.trim();
      const href = code === 'FR' ? '/' : code === 'EN' ? '/en/' : null;
      if (!href) continue;
      const a = document.createElement('a');
      for (const at of b.attributes) a.setAttribute(at.name, at.value);
      a.setAttribute('href', href); a.setAttribute('hreflang', code.toLowerCase());
      a.style.textDecoration = 'none'; a.textContent = code; b.replaceWith(a);
    }
    for (const el of root.querySelectorAll('[value]')) el.removeAttribute('value');
    for (const el of root.querySelectorAll('[style*="--zoom"]')) el.style.removeProperty('--zoom');
    const services = [...document.querySelectorAll('#services h3')].map((h3) => ({ name: h3.textContent.trim(), description: h3.nextElementSibling.textContent.trim() }));
    return { html: root.innerHTML, services, words: root.innerText.split(/\s+/).length, lang: document.documentElement.lang };
  });
  await page.context().close();
  if (out.lang !== lang) throw new Error(`expected ${lang}, page rendered ${out.lang}`);
  const note = `<noscript><p style="font-size: 13.5px; color: #b4502f; background: #f7e9e2; border-radius: 8px; padding: 10px 14px; margin: 0;">${esc(ORG.home[lang].noscript)}</p></noscript>`;
  out.html = out.html.replace(/(<form[^>]*>)/, '$1' + note);
  if (/<\/?x-dc|<script/i.test(out.html)) throw new Error('unexpected markup in the captured page');
  return out;
}

const between = (text, name, value) => {
  const re = new RegExp(`<!--${name}:START-->[\\s\\S]*?<!--${name}:END-->`);
  if (!re.test(text)) throw new Error(`markers ${name} not found`);
  return text.replace(re, () => `<!--${name}:START-->${value}<!--${name}:END-->`);
};

(async () => {
  const server = await serve(), port = server.address().port;
  const browser = await chromium.launch({ args: ['--no-sandbox'], ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
  try {
    const shots = {};
    for (const lang of Object.keys(ORG.home)) shots[lang] = await capture(browser, port, lang);
    const file = path.join(ROOT, 'index.html');
    let fr = fs.readFileSync(file, 'utf8');
    fr = between(between(fr, 'SEO', seoBlock('fr', shots.fr.services)), 'PRERENDER', shots.fr.html);
    fs.writeFileSync(file, fr);
    // The English page is the same file with its own language, tags and static copy.
    const tag = '<html lang="fr" data-page-lang="fr">';
    if (!fr.includes(tag)) throw new Error('html tag not found');
    let en = fr.replace(tag, '<html lang="en" data-page-lang="en">');
    en = between(between(en, 'SEO', seoBlock('en', shots.en.services)), 'PRERENDER', shots.en.html);
    fs.mkdirSync(path.join(ROOT, 'en'), { recursive: true });
    fs.writeFileSync(path.join(ROOT, 'en', 'index.html'), en);
    for (const lang of Object.keys(shots)) console.log(`${lang}: ${shots[lang].words} words captured, ${shots[lang].services.length} services, ${Math.round(shots[lang].html.length / 1024)} KB`);
  } finally { await browser.close(); server.close(); }
})().catch((e) => { console.error('PRERENDER FAILED:', e.message); process.exit(1); });
