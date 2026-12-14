# El temps

La previsió del temps, els mapes, els avisos i el clima del món, com a web app per al mòbil.

**https://sergimg18-ship-it.github.io/temps/**

La tasca programada «Temps» de Claude renova les dades de la pàgina cap a les 7 i cap a les 17, la publica a l'artefacte de Claude i, després, en copia l'HTML aquí amb `publica.py`. L'script hi afegeix la capçalera de l'app (manifest, icones i color de la barra) i el peu (service worker, botó de recarregar i avís de versió nova), i escriu `versio.json`, que és el que l'app mira per saber si hi ha una previsió més nova.

- `index.html` i `versio.json` se sobreescriuen a cada còpia: no els editeu a mà. El disseny i el comportament de la pàgina es canvien a l'artefacte de Claude.
- `publica.py`, `sw.js`, `manifest.webmanifest` i les icones són d'aquí i la tasca no els toca.
- `sw.js` desa l'última previsió perquè l'app s'obri sense connexió.
