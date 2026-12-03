# Sources du site

Ce dossier n'est pas publié (son nom commence par `_`). Il contient ce qui sert à
générer les pages statiques du site, lisibles sans JavaScript par les moteurs de
recherche et les assistants IA.

## Blog (français et anglais)

- `articles/*.html` : les articles en français. `articles-en/*.html` : leur traduction anglaise
  (reliée à l'article français par le champ `translation_of`).
  Chaque fichier commence par un bloc JSON (titre, description, points essentiels, FAQ,
  sources), puis une ligne `---`, puis le corps de l'article en HTML.
- `blog.css` : la feuille de style du blog.
- `build.py` : génère `blog/`, `en/blog/`, `sitemap.xml`, `robots.txt` et `llms.txt`.

      python3 _site-src/build.py

## Page d'accueil

La page d'accueil (`index.html`) est dessinée par JavaScript. Pour que les robots qui
n'exécutent pas JavaScript lisent quand même son contenu, `prerender.js` ouvre la page
dans un vrai navigateur, capture ce qu'elle affiche et l'enregistre dans
`<div id="prerender">`, avec les balises SEO et les données structurées. Il produit
aussi la version anglaise, `en/index.html`, à partir du même fichier.

**À relancer après toute modification de `index.html`** (textes, services, images) :

      node _site-src/prerender.js

Ne pas modifier `en/index.html` à la main : il est entièrement régénéré.

- `org.json` : nom, adresse, téléphone, zone desservie, titres et descriptions des deux
  pages d'accueil. Utilisé par les deux scripts.
