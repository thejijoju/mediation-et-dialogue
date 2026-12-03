# Sources du blog

Les pages de `/blog/` sont des fichiers HTML statiques générés à partir de ce dossier
(qui n'est pas publié sur le site, son nom commençant par `_`).

- `articles/*.html` : un fichier par article. En tête, un bloc JSON (titre, description,
  points essentiels, FAQ, sources), puis une ligne `---`, puis le corps de l'article en HTML.
- `blog.css` : la feuille de style du blog.
- `build.py` : génère `blog/`, `sitemap.xml`, `robots.txt` et `llms.txt`.

Pour modifier ou ajouter un article, éditer `articles/`, puis lancer depuis la racine du dépôt :

    python3 _blog-src/build.py .
