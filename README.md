# El temps

La previsió del temps, els mapes, els avisos i el clima del món, com a web app per al mòbil.

**https://sergimg18-ship-it.github.io/temps/**

Per instal·lar-la, obre l'adreça al mòbil i tria «Afegeix a la pantalla d'inici» (al menú del Chrome o al botó de compartir del Safari).

La pàgina es fa a Claude: la tasca programada «Temps» en renova les dades cap a les 7 i cap a les 17 i la publica a l'artefacte «El temps». Aquí n'hi ha una còpia: la tasca programada «El temps → app del mòbil» la fa cada dia a les 7:30 i a les 17:30 amb `python3 publica.py PAGINA.html`. L'script hi afegeix la capçalera de l'app (manifest, icones i color de la barra) i el peu (service worker, botó de recarregar i avís de versió nova), i escriu `versio.json`, que és el que l'app mira per saber si hi ha una previsió més nova.

- `index.html` i `versio.json` se sobreescriuen a cada còpia: no els editeu a mà. El disseny i el comportament de la pàgina es canvien a l'artefacte de Claude.
- `publica.py`, `sw.js`, `manifest.webmanifest` i les icones són d'aquí i la còpia no els toca. `icona.svg` i `icona-maskable.svg` són els dibuixos d'on surten les icones.
- `sw.js` desa l'última previsió perquè l'app s'obri sense connexió.
