#!/usr/bin/env python3
"""Static blog generator for mediationetdialogue.com (French and English).

Reads articles/*.html (French) and articles-en/*.html (English). Each file is a
JSON front matter, a line with ---, then the HTML body. Writes plain static
pages (no JavaScript needed to read them), plus sitemap.xml, robots.txt and
llms.txt.

    python3 _site-src/build.py            # from the repository root
"""
import json, re, html, sys, pathlib, datetime, urllib.parse

SRC = pathlib.Path(__file__).parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else SRC.parent   # repository root
ORGDATA = json.loads((SRC / 'org.json').read_text(encoding='utf-8'))
SITE = ORGDATA['site']
ORG_ID = SITE + '/#cabinet'
MONTHS = {
    'fr': ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
    'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
}

# Every piece of interface text, per language.
UI = {
 'fr': {
  'dir': 'articles', 'in_language': 'fr-FR', 'og_locale': 'fr_FR', 'home': '/', 'blog': '/blog/', 'legal': '/mentions-legales.html',
  'brand': 'Médiation & Dialogue', 'nav': ['Accueil', 'Services', 'À propos', 'Blog', 'Contact'], 'nav_aria': 'Navigation principale',
  'crumbs_aria': "Fil d'Ariane", 'published': 'Publié le', 'reading': 'Lecture : {n} min', 'byline': 'Médiation & Dialogue, Ferney-Voltaire',
  'essentiel': 'L’essentiel en bref', 'toc': 'Sommaire', 'faq': 'Questions fréquentes', 'sources': 'Sources', 'sources_note': '',
  'disclaimer': 'Cet article donne une information générale, à jour à sa date de publication. Il ne remplace pas un conseil juridique adapté à votre situation. Les exemples de situations sont fictifs et servent uniquement d’illustration.',
  'cta_aria': 'Prendre contact', 'cta_send': 'Envoyer une demande', 'cta_call': 'Appeler le 06 44 97 72 52',
  'author_p1': "Cabinet de médiation de Sylvie Kuenen, au 16 Grand' Rue à Ferney-Voltaire, dans le Pays de Gex, à quelques minutes de Genève. Médiation familiale, médiation de couple, conflits de voisinage, conflits au travail et différends entre entreprises.",
  'author_p2': 'Séances en personne ou en ligne, en français, anglais, allemand et russe. Premier échange gratuit de 20 minutes.',
  'related': 'À lire aussi', 'related_meta': '{cat} · {n} min de lecture',
  'address': "16 Grand' Rue, 01210 Ferney-Voltaire", 'phone_label': 'Téléphone', 'phone': '06 44 97 72 52',
  'tagline': 'Impartial · Confidentiel · En personne & en ligne', 'legal_label': 'MENTIONS LÉGALES', 'copyright': '© 2026 Médiation & Dialogue — Tous droits réservés',
  'other': ('en', 'English', 'Read in English'),
  'index_title': 'Blog médiation : famille, couple, entreprise | Pays de Gex & Genève',
  'index_desc': 'Comprendre la médiation avant de se lancer : séparation et garde des enfants, couple, alternative au tribunal, litiges entre entreprises, familles frontalières.',
  'index_name': 'Le blog de Médiation & Dialogue', 'index_kicker': 'Le blog', 'index_h1': 'Comprendre la médiation, avant de franchir la porte',
  'index_lede': "Séparation, tensions dans le couple, litige avec un partenaire commercial, famille installée entre la France et la Suisse : des réponses claires aux questions que l'on se pose avant une médiation, depuis Ferney-Voltaire, dans le Pays de Gex, aux portes de Genève.",
  'index_cta': ('Une question sur votre situation ?', 'Le premier échange de 20 minutes est gratuit et sans engagement. Il permet de vérifier ensemble si la médiation est adaptée, en toute confidentialité.'),
  'card_more': 'Lire l’article · {n} min →', 'articles_aria': 'Articles',
 },
 'en': {
  'dir': 'articles-en', 'in_language': 'en-GB', 'og_locale': 'en_GB', 'home': '/en/', 'blog': '/en/blog/', 'legal': '/mentions-legales.html?lang=en',
  'brand': 'Mediation & Dialogue', 'nav': ['Home', 'Services', 'About', 'Blog', 'Contact'], 'nav_aria': 'Main navigation',
  'crumbs_aria': 'Breadcrumb', 'published': 'Published on', 'reading': '{n} min read', 'byline': 'Mediation & Dialogue, Ferney-Voltaire',
  'essentiel': 'Key points', 'toc': 'Contents', 'faq': 'Frequently asked questions', 'sources': 'Sources',
  'sources_note': 'Most of these sources are official French or Swiss texts, published in French.',
  'disclaimer': 'This article gives general information, correct at its date of publication. It is not a substitute for legal advice on your own situation. The examples are fictional and serve only as illustrations.',
  'cta_aria': 'Get in touch', 'cta_send': 'Send an enquiry', 'cta_call': 'Call +33 6 44 97 72 52',
  'author_p1': "The mediation practice of Sylvie Kuenen, at 16 Grand' Rue in Ferney-Voltaire, in the Pays de Gex, a few minutes from Geneva. Family mediation, couples mediation, neighbour disputes, workplace conflicts and business disputes.",
  'author_p2': 'Sessions in person or online, in French, English, German and Russian. Free 20-minute introductory call.',
  'related': 'Further reading', 'related_meta': '{cat} · {n} min read',
  'address': "16 Grand' Rue, 01210 Ferney-Voltaire, France", 'phone_label': 'Phone', 'phone': '+33 6 44 97 72 52',
  'tagline': 'Impartial · Confidential · In person & online', 'legal_label': 'LEGAL NOTICE', 'copyright': '© 2026 Mediation & Dialogue — All rights reserved',
  'other': ('fr', 'Français', 'Lire en français'),
  'index_title': 'Mediation blog: family, couples, business | Geneva & Pays de Gex',
  'index_desc': 'Understand mediation before you start: separation and children, couples, mediation or court, business disputes, cross-border families near Geneva.',
  'index_name': 'The Mediation & Dialogue blog', 'index_kicker': 'The blog', 'index_h1': 'Understanding mediation before you walk through the door',
  'index_lede': 'Separation, tension in a couple, a dispute with a business partner, a family living between France and Switzerland: clear answers to the questions people ask before a mediation, from Ferney-Voltaire in the Pays de Gex, on Geneva’s doorstep.',
  'index_cta': ('A question about your situation?', 'The 20-minute introductory call is free and without obligation. It is a chance to check together whether mediation is suitable, in complete confidence.'),
  'card_more': 'Read the article · {n} min →', 'articles_aria': 'Articles',
 },
}

def org(lang):
    return {
      "@type": "ProfessionalService", "@id": ORG_ID, "name": ORGDATA['name'], "alternateName": ORGDATA['alternateName'],
      "description": ORGDATA['description'][lang], "url": SITE + "/", "logo": SITE + "/logo.jpeg", "image": SITE + "/hero-window.jpg",
      "telephone": ORGDATA['telephone'], "address": {"@type": "PostalAddress", **ORGDATA['address']},
      "areaServed": [{"@type": "AdministrativeArea", "name": n} for n in ORGDATA['areaServed']],
      "knowsLanguage": ORGDATA['languages'], "founder": {"@type": "Person", "name": ORGDATA['founder']},
    }

def esc(s): return html.escape(s, quote=True)
def strip_tags(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
def fmt_date(iso, lang):
    d = datetime.date.fromisoformat(iso)
    if lang == 'fr':
        return f"{d.day}{'er' if d.day == 1 else ''} {MONTHS['fr'][d.month-1]} {d.year}"
    return f"{d.day} {MONTHS['en'][d.month-1]} {d.year}"

def typo(s, lang):
    """Typography on text nodes only (never inside tags)."""
    parts = re.split(r'(<[^>]+>)', s)
    for i in range(0, len(parts), 2):
        t = parts[i]
        t = re.sub(r"(?<=\w)'(?=\w)", "\u2019", t)                     # typographic apostrophes
        if lang == 'fr':                                               # French spacing: no-break space before ? ! : ; and inside « »
            t = re.sub(r" ([?!:;»])", "\u00a0\\1", t)
            t = t.replace("« ", "«\u00a0")
            t = re.sub(r"(\d) (€|%|mois\b|ans\b|minutes\b|heures\b)", "\\1\u00a0\\2", t)
        parts[i] = t
    return ''.join(parts)

def label_tables(body):
    """Give every body cell a data-label (its column heading) so tables can stack on phones."""
    def one(m):
        t = m.group(0)
        heads = [strip_tags(h) for h in re.findall(r'<th>(.*?)</th>', re.search(r'<thead>.*?</thead>', t, re.S).group(0), re.S)]
        def row(r):
            i = [0]
            def cell(c):
                i[0] += 1
                label = heads[i[0]] if i[0] < len(heads) else ''
                return f'<td data-label="{esc(label)}">' if label else '<td>'
            return re.sub(r'<td>', cell, r.group(0))
        return re.sub(r'<tr>.*?</tr>', row, t, flags=re.S)
    return re.sub(r'<table>.*?</table>', one, body, flags=re.S)

def load(path, lang):
    raw = path.read_text(encoding='utf-8')
    head, body = raw.split('\n---\n', 1)
    meta = json.loads(head)
    meta['lang'] = lang
    for k in ('title', 'h1', 'short', 'description', 'lede', 'cta_title', 'cta_text'):
        meta[k] = typo(meta[k], lang)
    meta['essentiel'] = [typo(x, lang) for x in meta['essentiel']]
    meta['faq'] = [(typo(q, lang), typo(a, lang)) for q, a in meta['faq']]
    body = label_tables(typo(body, lang))
    meta['body'] = body.strip()
    meta['url'] = f"{SITE}{UI[lang]['blog']}{meta['slug']}/"
    words = len(strip_tags(body).split()) + sum(len((q + ' ' + strip_tags(a)).split()) for q, a in meta['faq'])
    meta['words'] = words
    meta['minutes'] = max(3, round(words / 210))
    meta['toc'] = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body)
    return meta

def head(lang, title, desc, url, og_type, jsonld, alternates):
    """alternates: {'fr': url, 'en': url} for the versions of this page that exist."""
    ui = UI[lang]
    alt = ''.join(f'<link rel="alternate" hreflang="{l}" href="{u}">\n' for l, u in alternates.items())
    if alternates:
        alt += f'<link rel="alternate" hreflang="x-default" href="{alternates.get("fr", url)}">\n'
    other_lang, other_name, other_title = ui['other']
    other_url = alternates.get(other_lang, SITE + UI[other_lang]['blog'])
    n = ui['nav']
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
{alt}<meta name="author" content="{esc(ui['brand'])}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(ORGDATA['name'])}">
<meta property="og:locale" content="{ui['og_locale']}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/hero-window.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/blog/blog.css">
<script type="application/ld+json">
{json.dumps(jsonld, ensure_ascii=False, indent=1)}
</script>
</head>
<body>
<header class="nav">
  <div class="nav-in">
    <a class="brand" href="{ui['home']}" title="{esc(n[0])}"><img src="/logo.jpeg" alt="" width="38" height="38"><span>{esc(ui['brand'])}</span></a>
    <nav class="nav-links" aria-label="{esc(ui['nav_aria'])}">
      <a class="hide-sm" href="{ui['home']}">{n[0]}</a>
      <a class="hide-sm" href="{ui['home']}#services">{n[1]}</a>
      <a class="hide-sm" href="{ui['home']}#apropos">{n[2]}</a>
      <a class="is-active" href="{ui['blog']}">{n[3]}</a>
      <a class="nav-cta" href="{ui['home']}#contact">{n[4]}</a>
      <a class="lang-link" href="{other_url.replace(SITE, '')}" hreflang="{other_lang}" lang="{other_lang}" title="{esc(other_title)}">{other_lang.upper()}</a>
    </nav>
  </div>
</header>
"""

def foot(lang):
    ui = UI[lang]
    tel = ORGDATA['telephone']
    return f"""
<footer class="footer">
  <div class="footer-in">
    <div>
      <strong>{esc(ui['brand'])}</strong>
      <span>{ui['address']}</span>
      <span>{ui['phone_label']}{' :' if lang == 'fr' else ':'} <a class="plain" href="tel:{tel}">{ui['phone']}</a></span>
    </div>
    <div class="right">
      <span>{esc(ui['tagline'])}</span>
      <span>Français · English · Deutsch · Русский</span>
      <span><a href="{ui['blog']}">BLOG</a> &nbsp;·&nbsp; <a href="{ui['legal']}">{ui['legal_label']}</a></span>
    </div>
  </div>
  <div class="copy">{esc(ui['copyright'])}</div>
</footer>
</body>
</html>
"""

def cta(lang, title, text):
    ui = UI[lang]
    return f"""
  <aside class="cta" aria-label="{esc(ui['cta_aria'])}">
    <h2>{title}</h2>
    <p>{text}</p>
    <div class="cta-row">
      <a class="btn btn-light" href="{ui['home']}#contact">{ui['cta_send']}</a>
      <a class="btn btn-ghost" href="tel:{ORGDATA['telephone']}">{ui['cta_call']}</a>
    </div>
  </aside>
"""

def author(lang):
    ui = UI[lang]
    return typo(f"""
  <div class="author">
    <img src="/logo.jpeg" alt="" width="64" height="64" loading="lazy">
    <div>
      <p class="author-name">{esc(ui['brand'])}</p>
      <p>{ui['author_p1']}</p>
      <p>{ui['author_p2']}</p>
    </div>
  </div>
""", lang)

def crumb_ld(lang, extra):
    ui = UI[lang]
    items = [(ui['nav'][0], SITE + ui['home']), (ui['nav'][3], SITE + ui['blog'])] + extra
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": name, "item": url} for i, (name, url) in enumerate(items)]}

def article_page(a, others, alternates):
    lang = a['lang']; ui = UI[lang]
    faq_ld = {"@type": "FAQPage", "@id": a['url'] + "#faq", "inLanguage": ui['in_language'], "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip_tags(ans)}} for q, ans in a['faq']]}
    post_ld = {"@type": "BlogPosting", "@id": a['url'] + "#article", "headline": a['h1'], "description": a['description'],
               "datePublished": a['date'], "dateModified": a.get('modified', a['date']), "inLanguage": ui['in_language'],
               "url": a['url'], "mainEntityOfPage": a['url'], "image": SITE + "/hero-window.jpg",
               "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
               "articleSection": a['category'], "keywords": ", ".join(a['keywords']), "wordCount": a['words'],
               "about": [{"@type": "Thing", "name": k} for k in a['about']]}
    ld = {"@context": "https://schema.org", "@graph": [org(lang), post_ld, crumb_ld(lang, [(a['h1'], a['url'])]), faq_ld]}
    out = head(lang, a['title'], a['description'], a['url'], 'article', ld, alternates)
    toc = a['toc'] + [('faq', ui['faq'])]
    nl = chr(10)
    def source(label, url):
        href = esc(urllib.parse.quote(url, safe=":/?#[]@!$&()*+,;=%"))
        host = esc(re.sub(r"^https?://(www[.])?", "", url).split("/")[0])
        return f'    <li>{typo(esc(label), lang)} — <a href="{href}" rel="noopener">{host}</a></li>'
    note = f'  <p class="sources-note">{ui["sources_note"]}</p>{nl}' if ui['sources_note'] else ''
    out += f"""<main class="wrap">
  <nav class="crumbs" aria-label="{esc(ui['crumbs_aria'])}"><a href="{ui['home']}">{ui['nav'][0]}</a><span aria-hidden="true">›</span><a href="{ui['blog']}">{ui['nav'][3]}</a><span aria-hidden="true">›</span>{esc(a['short'])}</nav>
  <article class="article">
  <p class="kicker">{esc(a['category'])}</p>
  <h1>{a['h1']}</h1>
  <p class="lede">{a['lede']}</p>
  <div class="meta"><span>{ui['published']} <time datetime="{a['date']}">{fmt_date(a['date'], lang)}</time></span><span>{typo(ui['reading'].format(n=a['minutes']), lang)}</span><span>{esc(ui['byline'])}</span></div>

  <section class="essentiel" aria-label="{esc(ui['essentiel'])}">
    <h2>{ui['essentiel']}</h2>
    <ul>
{nl.join('      <li>' + t + '</li>' for t in a['essentiel'])}
    </ul>
  </section>

  <nav class="toc" aria-label="{esc(ui['toc'])}">
    <p>{ui['toc']}</p>
    <ol>
{nl.join(f'      <li><a href="#{i}">{t}</a></li>' for i, t in toc)}
    </ol>
  </nav>

{a['body']}

  <section class="faq" aria-labelledby="faq">
  <h2 id="faq">{ui['faq']}</h2>
{nl.join(f'  <h3>{esc(q)}</h3>{nl}  <p>{ans}</p>' for q, ans in a['faq'])}
  </section>

  <section aria-labelledby="sources">
  <h2 id="sources">{ui['sources']}</h2>
{note}  <ol class="sources">
{nl.join(source(label, url) for label, url in a['sources'])}
  </ol>
  </section>

  <p class="disclaimer">{ui['disclaimer']}</p>
  </article>
{cta(lang, a['cta_title'], a['cta_text'])}
{author(lang)}
  <nav class="related" aria-label="{esc(ui['related'])}">
    <h2>{ui['related']}</h2>
    <ul>
{nl.join(f'      <li><a href="{ui["blog"]}{o["slug"]}/">{o["h1"]}<small>{esc(ui["related_meta"].format(cat=o["category"], n=o["minutes"]))}</small></a></li>' for o in others)}
    </ul>
  </nav>
</main>
"""
    return out + foot(lang)

def index_page(lang, arts, alternates):
    ui = UI[lang]; url = SITE + ui['blog']; nl = chr(10)
    title, desc = typo(ui['index_title'], lang), typo(ui['index_desc'], lang)
    ld = {"@context": "https://schema.org", "@graph": [org(lang),
          {"@type": "Blog", "@id": url + "#blog", "url": url, "name": ui['index_name'], "description": desc, "inLanguage": ui['in_language'],
           "publisher": {"@id": ORG_ID},
           "blogPost": [{"@type": "BlogPosting", "headline": a['h1'], "url": a['url'], "datePublished": a['date'], "description": a['description']} for a in arts]},
          crumb_ld(lang, [])]}
    out = head(lang, title, desc, url, 'website', ld, alternates)
    cards = []
    for i, a in enumerate(arts):
        cards.append(f"""    <a class="card{' card-wide' if i == 0 and len(arts) % 2 else ''}" href="{ui['blog']}{a['slug']}/">
      <p class="kicker">{esc(a['category'])}</p>
      <h2>{a['h1']}</h2>
      <p>{esc(a['description'])}</p>
      <span class="more">{ui['card_more'].format(n=a['minutes'])}</span>
    </a>""")
    out += f"""<main class="wrap-wide">
  <nav class="crumbs" aria-label="{esc(ui['crumbs_aria'])}"><a href="{ui['home']}">{ui['nav'][0]}</a><span aria-hidden="true">›</span>{ui['nav'][3]}</nav>
  <section class="blog-hero">
    <p class="kicker">{ui['index_kicker']}</p>
    <h1>{typo(ui['index_h1'], lang)}</h1>
    <p class="lede">{typo(ui['index_lede'], lang)}</p>
  </section>
  <section class="cards" aria-label="{ui['articles_aria']}">
{nl.join(cards)}
  </section>
</main>
<div class="wrap">
{typo(cta(lang, *ui['index_cta']), lang)}
</div>
"""
    return out + foot(lang)

def main():
    arts = {lang: sorted((load(p, lang) for p in (SRC / UI[lang]['dir']).glob('*.html')), key=lambda a: a['order']) for lang in UI}
    fr_by_slug = {a['slug']: a for a in arts['fr']}
    en_by_fr = {a['translation_of']: a for a in arts['en']}
    for a in arts['en']:
        assert a['translation_of'] in fr_by_slug, f"{a['slug']}: unknown translation_of"

    def alternates(a):
        fr = a if a['lang'] == 'fr' else fr_by_slug[a['translation_of']]
        alt = {'fr': fr['url']}
        if fr['slug'] in en_by_fr:
            alt['en'] = en_by_fr[fr['slug']]['url']
        return alt

    (OUT / 'blog').mkdir(exist_ok=True)
    (OUT / 'blog' / 'blog.css').write_text((SRC / 'blog.css').read_text(encoding='utf-8'), encoding='utf-8')
    index_alt = {lang: SITE + UI[lang]['blog'] for lang in UI if arts[lang]}
    pages = []   # (url, lastmod, priority, alternates)
    for lang in UI:
        if not arts[lang]:
            continue
        base = OUT / UI[lang]['blog'].strip('/')
        base.mkdir(parents=True, exist_ok=True)
        for a in arts[lang]:
            d = base / a['slug']; d.mkdir(exist_ok=True)
            alt = alternates(a)
            (d / 'index.html').write_text(article_page(a, [o for o in arts[lang] if o is not a], alt), encoding='utf-8')
            pages.append((a['url'], a.get('modified', a['date']), '0.8', alt))
            print(f"  [{lang}] {a['slug']}: {a['words']} words, {a['minutes']} min, title {len(a['title'])}, desc {len(a['description'])}, {len(a['faq'])} FAQ, {len(a['sources'])} sources")
        (base / 'index.html').write_text(index_page(lang, arts[lang], index_alt), encoding='utf-8')

    today = max(a.get('modified', a['date']) for a in arts['fr'] + arts['en'])
    home_alt = {'fr': SITE + '/', 'en': SITE + '/en/'}
    urls = [(SITE + '/', today, '1.0', home_alt), (SITE + '/en/', today, '0.9', home_alt)]
    urls += [(SITE + UI[lang]['blog'], today, '0.8', index_alt) for lang in UI if arts[lang]]
    urls += pages + [(SITE + '/mentions-legales.html', today, '0.2', {})]
    def entry(u, m, p, alt):
        links = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{h}"/>' for l, h in alt.items()) if len(alt) > 1 else ''
        return f'  <url><loc>{u}</loc><lastmod>{m}</lastmod><priority>{p}</priority>{links}</url>\n'
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' +
        ''.join(entry(*u) for u in urls) + '</urlset>\n', encoding='utf-8')
    (OUT / 'robots.txt').write_text(f"# Tous les robots sont les bienvenus, y compris les assistants IA.\n# All crawlers are welcome, including AI assistants.\nUser-agent: *\nAllow: /\nDisallow: /activation-formulaire.html\nDisallow: /project/\nDisallow: /chats/\n\nSitemap: {SITE}/sitemap.xml\n", encoding='utf-8')

    tel = '+33 6 44 97 72 52'
    llms = ["# Médiation & Dialogue", "",
            "> " + ORGDATA['description']['fr'] + " Cabinet de Sylvie Kuenen. Premier échange gratuit de 20 minutes.", "",
            "- Adresse : 16 Grand' Rue, 01210 Ferney-Voltaire, France", f"- Téléphone : {tel}", f"- Site et formulaire de contact : {SITE}/", "",
            "## Articles (français)", ""]
    llms += [f"- [{strip_tags(a['h1'])}]({a['url']}): {a['description']}" for a in arts['fr']]
    llms += ["", "## In English", "",
             "> " + ORGDATA['description']['en'] + " The practice of Sylvie Kuenen. Free 20-minute introductory call.", "",
             "- Address: 16 Grand' Rue, 01210 Ferney-Voltaire, France", f"- Phone: {tel}", f"- Home page and contact form: {SITE}/en/", "",
             "### Articles (English)", ""]
    llms += [f"- [{strip_tags(a['h1'])}]({a['url']}): {a['description']}" for a in arts['en']]
    llms += ["", "## Pages", "", f"- [Accueil]({SITE}/): services, déroulement d'une médiation, contact", f"- [Home page in English]({SITE}/en/): services, how a mediation works, contact",
             f"- [Blog]({SITE}/blog/) · [Blog in English]({SITE}/en/blog/)", f"- [Mentions légales]({SITE}/mentions-legales.html)", ""]
    (OUT / 'llms.txt').write_text('\n'.join(llms), encoding='utf-8')
    print(f"{len(arts['fr'])} articles (fr), {len(arts['en'])} articles (en), indexes, sitemap.xml, robots.txt, llms.txt")

main()
