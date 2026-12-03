#!/usr/bin/env python3
"""Static blog generator for mediationetdialogue.com.
Reads articles/*.html (JSON front matter, a line with ---, then the HTML body)
and writes plain static pages (no JavaScript needed to read them)."""
import json, re, html, sys, pathlib, datetime, urllib.parse

SRC = pathlib.Path(__file__).parent
OUT = pathlib.Path(sys.argv[1])            # repository root
SITE = 'https://mediationetdialogue.com'
ORG_ID = SITE + '/#cabinet'
MONTHS = ['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre']

ORG = {
  "@type": "ProfessionalService", "@id": ORG_ID,
  "name": "Médiation & Dialogue",
  "description": "Cabinet de médiation à Ferney-Voltaire (Pays de Gex), aux portes de Genève : médiation familiale, séparation et divorce, médiation de couple, conflits de voisinage, conflits au travail et litiges entre entreprises. En personne et en ligne.",
  "url": SITE + "/", "logo": SITE + "/logo.jpeg", "image": SITE + "/hero-window.jpg",
  "telephone": "+33644977252",
  "address": {"@type": "PostalAddress", "streetAddress": "16 Grand' Rue", "postalCode": "01210",
              "addressLocality": "Ferney-Voltaire", "addressRegion": "Auvergne-Rhône-Alpes", "addressCountry": "FR"},
  "areaServed": [{"@type": "AdministrativeArea", "name": n} for n in
                 ["Pays de Gex", "Ferney-Voltaire", "Gex", "Saint-Genis-Pouilly", "Divonne-les-Bains", "Prévessin-Moëns", "Thoiry", "Ain", "Genève", "Canton de Genève"]],
  "knowsLanguage": ["fr", "en", "de", "ru"],
  "founder": {"@type": "Person", "name": "Sylvie Kuenen"},
}

def esc(s): return html.escape(s, quote=True)
def strip_tags(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
def fr_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day}{'er' if d.day == 1 else ''} {MONTHS[d.month-1]} {d.year}"

def typo(s):
    parts = re.split(r'(<[^>]+>)', s)
    for i in range(0, len(parts), 2):
        t = parts[i]
        t = re.sub(r" ([?!:;»])", "\u00a0\\1", t)
        t = t.replace("« ", "«\u00a0")
        t = re.sub(r"(?<=\w)'(?=\w)", "\u2019", t)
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

def load(path):
    raw = path.read_text(encoding='utf-8')
    head, body = raw.split('\n---\n', 1)
    meta = json.loads(head)
    for k in ('title', 'h1', 'short', 'description', 'lede', 'cta_title', 'cta_text'):
        meta[k] = typo(meta[k])
    meta['essentiel'] = [typo(x) for x in meta['essentiel']]
    meta['faq'] = [(typo(q), typo(a)) for q, a in meta['faq']]
    body = label_tables(typo(body))
    meta['body'] = body.strip()
    meta['url'] = f"{SITE}/blog/{meta['slug']}/"
    words = len(strip_tags(body).split()) + sum(len((q + ' ' + strip_tags(a)).split()) for q, a in meta['faq'])
    meta['words'] = words
    meta['minutes'] = max(3, round(words / 210))
    meta['toc'] = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body)
    return meta

def head(title, desc, url, og_type, jsonld):
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="author" content="Médiation &amp; Dialogue">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Médiation &amp; Dialogue">
<meta property="og:locale" content="fr_FR">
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
    <a class="brand" href="/" title="Accueil"><img src="/logo.jpeg" alt="" width="38" height="38"><span>Médiation &amp; Dialogue</span></a>
    <nav class="nav-links" aria-label="Navigation principale">
      <a class="hide-sm" href="/">Accueil</a>
      <a class="hide-sm" href="/#services">Services</a>
      <a class="hide-sm" href="/#apropos">À propos</a>
      <a class="is-active" href="/blog/">Blog</a>
      <a class="nav-cta" href="/#contact">Contact</a>
    </nav>
  </div>
</header>
"""

FOOT = """
<footer class="footer">
  <div class="footer-in">
    <div>
      <strong>Médiation &amp; Dialogue</strong>
      <span>16 Grand' Rue, 01210 Ferney-Voltaire</span>
      <span>Téléphone : <a class="plain" href="tel:+33644977252">06 44 97 72 52</a></span>
    </div>
    <div class="right">
      <span>Impartial · Confidentiel · En personne &amp; en ligne</span>
      <span>Français · English · Deutsch · Русский</span>
      <span><a href="/blog/">BLOG</a> &nbsp;·&nbsp; <a href="/mentions-legales.html">MENTIONS LÉGALES</a></span>
    </div>
  </div>
  <div class="copy">© 2026 Médiation &amp; Dialogue — Tous droits réservés</div>
</footer>
</body>
</html>
"""

CTA = """
  <aside class="cta" aria-label="Prendre contact">
    <h2>{title}</h2>
    <p>{text}</p>
    <div class="cta-row">
      <a class="btn btn-light" href="/#contact">Envoyer une demande</a>
      <a class="btn btn-ghost" href="tel:+33644977252">Appeler le 06 44 97 72 52</a>
    </div>
  </aside>
"""

AUTHOR = """
  <div class="author">
    <img src="/logo.jpeg" alt="" width="64" height="64" loading="lazy">
    <div>
      <p class="author-name">Médiation &amp; Dialogue</p>
      <p>Cabinet de médiation de Sylvie Kuenen, au 16 Grand' Rue à Ferney-Voltaire, dans le Pays de Gex, à quelques minutes de Genève. Médiation familiale, médiation de couple, conflits de voisinage, conflits au travail et différends entre entreprises.</p>
      <p>Séances en personne ou en ligne, en français, anglais, allemand et russe. Premier échange gratuit de 20 minutes.</p>
    </div>
  </div>
"""

def article_page(a, others):
    faq_ld = {"@type": "FAQPage", "@id": a['url'] + "#faq", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip_tags(ans)}} for q, ans in a['faq']]}
    post_ld = {"@type": "BlogPosting", "@id": a['url'] + "#article", "headline": a['h1'], "description": a['description'],
               "datePublished": a['date'], "dateModified": a.get('modified', a['date']), "inLanguage": "fr-FR",
               "url": a['url'], "mainEntityOfPage": a['url'], "image": SITE + "/hero-window.jpg",
               "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
               "articleSection": a['category'], "keywords": ", ".join(a['keywords']), "wordCount": a['words'],
               "about": [{"@type": "Thing", "name": k} for k in a['about']]}
    crumbs_ld = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + "/blog/"},
        {"@type": "ListItem", "position": 3, "name": a['h1'], "item": a['url']}]}
    ld = {"@context": "https://schema.org", "@graph": [ORG, post_ld, crumbs_ld, faq_ld]}
    out = head(a['title'], a['description'], a['url'], 'article', ld)
    toc = a['toc'] + [('faq', 'Questions fréquentes')]
    out += f"""<main class="wrap">
  <nav class="crumbs" aria-label="Fil d'Ariane"><a href="/">Accueil</a><span aria-hidden="true">›</span><a href="/blog/">Blog</a><span aria-hidden="true">›</span>{esc(a['short'])}</nav>
  <article class="article">
  <p class="kicker">{esc(a['category'])}</p>
  <h1>{a['h1']}</h1>
  <p class="lede">{a['lede']}</p>
  <div class="meta"><span>Publié le <time datetime="{a['date']}">{fr_date(a['date'])}</time></span><span>Lecture : {a['minutes']} min</span><span>Médiation &amp; Dialogue, Ferney-Voltaire</span></div>

  <section class="essentiel" aria-label="L'essentiel">
    <h2>L’essentiel en bref</h2>
    <ul>
{chr(10).join('      <li>' + t + '</li>' for t in a['essentiel'])}
    </ul>
  </section>

  <nav class="toc" aria-label="Sommaire">
    <p>Sommaire</p>
    <ol>
{chr(10).join(f'      <li><a href="#{i}">{t}</a></li>' for i, t in toc)}
    </ol>
  </nav>

{a['body']}

  <section class="faq" aria-labelledby="faq">
  <h2 id="faq">Questions fréquentes</h2>
{chr(10).join(f'  <h3>{esc(q)}</h3>{chr(10)}  <p>{ans}</p>' for q, ans in a['faq'])}
  </section>

  <section aria-labelledby="sources">
  <h2 id="sources">Sources</h2>
  <ol class="sources">
{chr(10).join(f'    <li>{typo(esc(label))} — <a href="{esc(urllib.parse.quote(url, safe=":/?#[]@!$&()*+,;=%"))}" rel="noopener">{esc(re.sub(r"^https?://(www[.])?", "", url).split("/")[0])}</a></li>' for label, url in a['sources'])}
  </ol>
  </section>

  <p class="disclaimer">Cet article donne une information générale, à jour à sa date de publication. Il ne remplace pas un conseil juridique adapté à votre situation. Les exemples de situations sont fictifs et servent uniquement d’illustration.</p>
  </article>
{CTA.format(title=a['cta_title'], text=a['cta_text'])}
{typo(AUTHOR)}
  <nav class="related" aria-label="À lire aussi">
    <h2>À lire aussi</h2>
    <ul>
{chr(10).join(f'      <li><a href="/blog/{o["slug"]}/">{o["h1"]}<small>{esc(o["category"])} · {o["minutes"]} min de lecture</small></a></li>' for o in others)}
    </ul>
  </nav>
</main>
"""
    return out + FOOT

def index_page(arts):
    url = SITE + '/blog/'
    title = "Blog médiation : famille, couple, entreprise | Pays de Gex & Genève"
    desc = "Comprendre la médiation avant de se lancer : séparation et garde des enfants, médiation de couple, alternative au tribunal, litiges entre entreprises, familles transfrontalières France-Suisse."
    ld = {"@context": "https://schema.org", "@graph": [ORG,
          {"@type": "Blog", "@id": url + "#blog", "url": url, "name": "Le blog de Médiation & Dialogue", "description": desc, "inLanguage": "fr-FR",
           "publisher": {"@id": ORG_ID},
           "blogPost": [{"@type": "BlogPosting", "headline": a['h1'], "url": a['url'], "datePublished": a['date'], "description": a['description']} for a in arts]},
          {"@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Accueil", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Blog", "item": url}]}]}
    out = head(title, desc, url, 'website', ld)
    cards = []
    for i, a in enumerate(arts):
        cards.append(f"""    <a class="card{' card-wide' if i == 0 and len(arts) % 2 else ''}" href="/blog/{a['slug']}/">
      <p class="kicker">{esc(a['category'])}</p>
      <h2>{a['h1']}</h2>
      <p>{esc(a['description'])}</p>
      <span class="more">Lire l’article · {a['minutes']} min →</span>
    </a>""")
    out += f"""<main class="wrap-wide">
  <nav class="crumbs" aria-label="Fil d'Ariane"><a href="/">Accueil</a><span aria-hidden="true">›</span>Blog</nav>
  <section class="blog-hero">
    <p class="kicker">Le blog</p>
    <h1>Comprendre la médiation, avant de franchir la porte</h1>
    <p class="lede">Séparation, tensions dans le couple, litige avec un partenaire commercial, famille installée entre la France et la Suisse : des réponses claires aux questions que l’on se pose avant une médiation, depuis Ferney-Voltaire, dans le Pays de Gex, aux portes de Genève.</p>
  </section>
  <section class="cards" aria-label="Articles">
{chr(10).join(cards)}
  </section>
</main>
<div class="wrap">
{typo(CTA.format(title="Une question sur votre situation ?", text="Le premier échange de 20 minutes est gratuit et sans engagement. Il permet de vérifier ensemble si la médiation est adaptée, en toute confidentialité."))}
</div>
"""
    return out + FOOT

def main():
    arts = sorted((load(p) for p in (SRC / 'articles').glob('*.html')), key=lambda a: a['order'])
    blog = OUT / 'blog'; blog.mkdir(exist_ok=True)
    (blog / 'blog.css').write_text((SRC / 'blog.css').read_text(encoding='utf-8'), encoding='utf-8')
    for a in arts:
        d = blog / a['slug']; d.mkdir(exist_ok=True)
        (d / 'index.html').write_text(article_page(a, [o for o in arts if o is not a]), encoding='utf-8')
        print(f"  {a['slug']}: {a['words']} mots, {a['minutes']} min, title {len(a['title'])} car., desc {len(a['description'])} car., {len(a['faq'])} FAQ, {len(a['sources'])} sources")
    (blog / 'index.html').write_text(index_page(arts), encoding='utf-8')
    today = max(a.get('modified', a['date']) for a in arts)
    urls = [(SITE + '/', today, '1.0'), (SITE + '/blog/', today, '0.8')] + [(a['url'], a.get('modified', a['date']), '0.8') for a in arts] + [(SITE + '/mentions-legales.html', today, '0.2')]
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        ''.join(f'  <url><loc>{u}</loc><lastmod>{m}</lastmod><priority>{p}</priority></url>\n' for u, m, p in urls) + '</urlset>\n', encoding='utf-8')
    (OUT / 'robots.txt').write_text(f"# Tous les robots sont les bienvenus, y compris les assistants IA.\nUser-agent: *\nAllow: /\nDisallow: /activation-formulaire.html\nDisallow: /project/\nDisallow: /chats/\n\nSitemap: {SITE}/sitemap.xml\n", encoding='utf-8')
    llms = ["# Médiation & Dialogue", "",
            "> Cabinet de médiation de Sylvie Kuenen à Ferney-Voltaire (Ain, Pays de Gex, France), à quelques minutes de Genève. Médiation familiale (séparation, divorce, garde des enfants), médiation de couple, conflits de voisinage, conflits au travail et litiges entre entreprises. Séances en personne ou en ligne, en français, anglais, allemand et russe. Premier échange gratuit de 20 minutes.", "",
            "- Adresse : 16 Grand' Rue, 01210 Ferney-Voltaire, France", "- Téléphone : +33 6 44 97 72 52", f"- Site et formulaire de contact : {SITE}/", "",
            "## Articles", ""]
    llms += [f"- [{strip_tags(a['h1'])}]({a['url']}): {a['description']}" for a in arts]
    llms += ["", "## Pages", "", f"- [Accueil]({SITE}/): services, déroulement d'une médiation, contact", f"- [Blog]({SITE}/blog/): tous les articles", f"- [Mentions légales]({SITE}/mentions-legales.html)", ""]
    (OUT / 'llms.txt').write_text('\n'.join(llms), encoding='utf-8')
    print(f"{len(arts)} articles, index, sitemap.xml, robots.txt, llms.txt")

main()
