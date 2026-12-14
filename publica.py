#!/usr/bin/env python3
"""Publica «El temps» a la web app del mòbil (GitHub Pages).

La tasca programada «Temps» actualitza les dades de la pàgina i la publica a l'artefacte de Claude;
després se'n fa una còpia aquí amb aquest script, que escriu sempre a la carpeta on és ell.

  python3 publica.py PAGINA.html
      Escriu index.html a partir de la pàgina publicada a l'artefacte: el document que comença pel
      <title> o la pàgina sencera tal com la serveix Claude. Hi afegeix la capçalera de l'app
      (manifest, icones i color de la barra) i el peu (service worker, botó de recarregar i avís
      de versió nova), i escriu versio.json, que és el que l'app mira per saber si n'hi ha una de
      més nova. Acaba amb una sola línia:
        OK index.html · ...      s'ha escrit i s'ha de pujar
        SENSE CANVIS · ...       la pàgina és la mateixa que ja hi havia: no cal pujar res
        ERROR: ...               la pàgina és incompleta: no s'ha tocat res

La pàgina es copia tal com és. L'únic que se'n treu és l'identificador de la tasca programada,
que només serveix dins de Claude (el botó «Actualitza» de l'artefacte) i no ha de ser públic.
"""
import datetime
import hashlib
import json
import os
import re
import sys

ARREL = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(ARREL, "index.html")
VERSIO = os.path.join(ARREL, "versio.json")
MIDA_MINIMA = 300000
BLOCS = ["WEATHER_DATA", "ALERTS_DATA", "SPAIN_DATA", "CATFC_DATA", "METEOCAT_DATA", "WORLD_DATA"]

CAPCALERA = """<!doctype html>
<html lang="ca">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>El temps</title>
<meta name="description" content="Previsió del temps, mapes, avisos i clima del món.">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#0E1620">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" href="icon-192.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="El temps">
<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style>
<style id="app-github">
/* només a l'app del mòbil (GitHub Pages): el botó de recarregar de la capçalera i els seus avisos */
#btn-app-recarrega svg{width:18px;height:18px;flex:none;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
#btn-app-recarrega.gira svg{animation:app-gira .8s linear infinite}
@keyframes app-gira{to{transform:rotate(360deg)}}
.app-avis{position:fixed;left:50%;bottom:calc(22px + env(safe-area-inset-bottom,0px));transform:translate(-50%,12px);z-index:80;box-sizing:border-box;
  width:max-content;max-width:min(92vw,460px);padding:10px 16px;border-radius:16px;background:var(--text-primary,#16212d);color:var(--page,#fff);
  font:600 14px/1.35 system-ui,-apple-system,"Segoe UI",sans-serif;text-align:center;box-shadow:0 10px 30px -10px rgba(0,0,0,.5);
  opacity:0;pointer-events:none;transition:opacity .2s ease,transform .2s ease}
.app-avis.on{opacity:1;transform:translate(-50%,0)}
@media (max-width:640px){
  #btn-app-recarrega svg{width:21px;height:21px}
  #btn-app-recarrega .app-nom{display:none}
  .app-avis{bottom:calc(var(--app-peu,58px) + env(safe-area-inset-bottom,0px) + 14px)}
}
</style>
</head>
<body>
"""

MARCA_PEU = "<!-- APP_MOBIL -->"
PEU = MARCA_PEU + """
<script>
/* El temps · app del mòbil (GitHub Pages). Això no és a l'artefacte de Claude: ho afegeix publica.py.
   - Pinta la barra del sistema del color del cel de dalt de tot (o del de la pàgina, quan els selectors hi són enganxats).
   - Desa la pàgina perquè s'obri sense connexió (sw.js).
   - Quan l'app torna a primer pla mira versio.json i, si hi ha una previsió més nova (o ha canviat el dia), es torna a carregar.
   - Posa a la capçalera un botó per mirar-ho a mà. Les dades no es consulten des d'aquí: les renova la tasca «Temps». */
(function () {
  "use strict";
  var VERSIO = "__VERSIO__", PUBLICAT = "__PUBLICAT__";
  var arrel = document.documentElement, carregat = new Date();

  /* --- color de la barra del sistema --- */
  var meta = document.querySelector('meta[name="theme-color"]'), sonda = null, pendent = false;
  function hex(c) {
    var m = /^rgba?\\(\\s*([\\d.]+)[,\\s]+([\\d.]+)[,\\s]+([\\d.]+)(?:[,\\s\\/]+([\\d.]+%?))?\\s*\\)$/.exec(c || ""), v;
    if (m) { if (m[4] !== undefined && parseFloat(m[4]) === 0) return null; v = [+m[1], +m[2], +m[3]]; }
    else if ((m = /^color\\(srgb\\s+([\\d.eE+-]+)\\s+([\\d.eE+-]+)\\s+([\\d.eE+-]+)/.exec(c || ""))) v = [m[1] * 255, m[2] * 255, m[3] * 255];
    else return null;
    return "#" + v.map(function (x) { x = Math.max(0, Math.min(255, Math.round(x))); return (x < 16 ? "0" : "") + x.toString(16); }).join("");
  }
  function colorDe(expr, on) {
    if (!sonda) { sonda = document.createElement("i"); sonda.setAttribute("aria-hidden", "true"); sonda.style.cssText = "position:absolute;width:0;height:0;visibility:hidden;pointer-events:none"; }
    if (sonda.parentNode !== on) on.appendChild(sonda);
    sonda.style.backgroundColor = "";
    sonda.style.backgroundColor = expr;
    return hex(getComputedStyle(sonda).backgroundColor);
  }
  function barra() {
    pendent = false;
    try {
      var cel = document.querySelector(".cel-ara");
      var enganxat = document.querySelector("[role=tabpanel]:not([hidden]) > .selectors.ca-enganxat");
      var c = (cel && !enganxat) ? colorDe("color-mix(in srgb,var(--ca-s) var(--ca-f),var(--page))", cel) : null;
      if (!c) c = colorDe("var(--page)", document.body);
      if (c && meta && meta.getAttribute("content") !== c) meta.setAttribute("content", c);
    } catch (e) {}
  }
  function demanaBarra() { if (!pendent) { pendent = true; setTimeout(barra, 60); } }
  if (window.MutationObserver) {
    var ull = new MutationObserver(demanaBarra);
    ull.observe(arrel, { attributes: true, attributeFilter: ["data-theme", "data-format"] });
    var capa = document.querySelector(".cel-ara");
    if (capa) ull.observe(capa, { attributes: true, attributeFilter: ["data-cel", "data-nit"] });
    document.querySelectorAll("[role=tabpanel]").forEach(function (p) {
      ull.observe(p, { attributes: true, attributeFilter: ["hidden"] });
      var s = p.querySelector(":scope > .selectors");
      if (s) ull.observe(s, { attributes: true, attributeFilter: ["class"] });
    });
  }
  barra();
  addEventListener("load", demanaBarra);

  /* --- sense connexió --- */
  if ("serviceWorker" in navigator) addEventListener("load", function () {
    navigator.serviceWorker.register("sw.js").catch(function () {});
  });

  /* --- avisos --- */
  var avis = null, avisT = 0;
  function avisa(text) {
    if (!avis) { avis = document.createElement("div"); avis.className = "app-avis"; avis.setAttribute("role", "status"); document.body.appendChild(avis); }
    avis.textContent = text;
    void avis.offsetWidth;
    avis.classList.add("on");
    clearTimeout(avisT);
    avisT = setTimeout(function () { avis.classList.remove("on"); }, 4200);
  }
  function quan() {
    var d = new Date(PUBLICAT);
    if (isNaN(d)) return "";
    var hora = d.toLocaleTimeString("ca", { hour: "numeric", minute: "2-digit" });
    var avui = new Date(), ahir = new Date(avui.getTime() - 86400000);
    if (d.toDateString() === avui.toDateString()) return "avui a les " + hora;
    if (d.toDateString() === ahir.toDateString()) return "ahir a les " + hora;
    return d.toLocaleDateString("ca", { day: "numeric", month: "long" }) + " a les " + hora;
  }

  /* --- versió nova --- */
  var CLAU = "temps-app-recarrega", darrera = 0;
  function recarrega(nova, aMa) {
    var ant = null;
    try { ant = JSON.parse(sessionStorage.getItem(CLAU) || "null"); } catch (e) {}
    /* si ja s'ha provat fa poc i la pàgina nova encara no ha arribat, no es queda donant voltes */
    if (!aMa && ant && ant.v === nova && Date.now() - ant.t < 600000) return;
    try { sessionStorage.setItem(CLAU, JSON.stringify({ v: nova, t: Date.now() })); } catch (e) {}
    location.reload();
  }
  /* només compta una versió més nova que la que es mostra: els servidors de GitHub poden donar uns minuts una còpia vella de versio.json */
  function mesNova(p) {
    var a = Date.parse(p), b = Date.parse(PUBLICAT);
    return isNaN(a) || isNaN(b) || a > b;
  }
  function comprova(aMa) {
    var ara = Date.now();
    if (!aMa && ara - darrera < 120000) return Promise.resolve(false);
    darrera = ara;
    return fetch("versio.json?t=" + ara, { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (v) {
        if (v && v.versio && v.versio !== VERSIO && mesNova(v.publicat)) { recarrega(v.versio, aMa); return true; }
        if (aMa) { var q = quan(); avisa("Ja tens l'última previsió" + (q ? " (publicada " + q + ")" : "") + ". Es renova cap a les 7 i cap a les 17."); }
        return false;
      })
      .catch(function () { if (aMa) avisa("Sense connexió: es mostra l'última previsió desada."); return false; });
  }
  function torna() {
    /* un altre dia: es torna a carregar perquè «Avui» sigui avui, encara que la previsió sigui la mateixa */
    if (new Date().toDateString() !== carregat.toDateString()) {
      if (navigator.onLine === false) return;
      var ant = null;
      try { ant = JSON.parse(sessionStorage.getItem(CLAU) || "null"); } catch (e) {}
      if (ant && ant.v === "dia" && Date.now() - ant.t < 600000) return;
      try { sessionStorage.setItem(CLAU, JSON.stringify({ v: "dia", t: Date.now() })); } catch (e) {}
      location.reload();
      return;
    }
    comprova(false);
  }
  document.addEventListener("visibilitychange", function () { if (!document.hidden) torna(); });
  addEventListener("pageshow", function (e) { if (e.persisted) torna(); });
  addEventListener("online", function () { comprova(false); });
  addEventListener("load", function () { setTimeout(function () { comprova(false); }, 4000); });

  /* --- botó de la capçalera --- */
  var accions = document.querySelector(".header-actions");
  if (accions) {
    var b = document.createElement("button");
    b.className = "btn"; b.id = "btn-app-recarrega"; b.type = "button";
    b.title = "Mira si hi ha una previsió més nova (es renova cap a les 7 i cap a les 17)";
    b.setAttribute("aria-label", "Mira si hi ha una previsió més nova");
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21.46 5.12v5.16H16.3"/><path d="M19.3 14.58a7.74 7.74 0 1 1-1.82-8.05l3.98 3.75"/></svg><span class="app-nom">Recarrega</span>';
    accions.insertBefore(b, accions.firstChild);
    b.addEventListener("click", function () {
      if (b.disabled) return;
      b.disabled = true; b.classList.add("gira");
      comprova(true).then(function () { setTimeout(function () { b.disabled = false; b.classList.remove("gira"); }, 700); });
    });
  }
})();
</script>
</body>
</html>
"""


def ara_madrid():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Europe/Madrid")).replace(microsecond=0)
    except Exception:
        return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def falla(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def contingut(text):
    """Treu l'embolcall <html>/<head>/<body> si n'hi ha i retorna el document de la pàgina."""
    t = text.lstrip("﻿")
    cap = t.lstrip()[:200].lower()
    if cap.startswith("<!doctype") or cap.startswith("<html"):
        inici = t[:5000].lower()
        i = inici.find("<body")
        if i < 0:
            falla("la pàgina té <html> però no trobo <body> al principi")
        t = t[inici.index(">", i) + 1:]
        t = re.sub(r"(?is)\s*</body>\s*(</html>\s*)?$", "", t)
    if MARCA_PEU in t:
        t = t[:t.index(MARCA_PEU)]
    return t.strip("\n") + "\n"


def comprova(doc):
    """Diu què li falta a la pàgina per poder-la publicar, o None si és sencera."""
    if len(doc) < MIDA_MINIMA:
        return "la pàgina és massa curta (%d caràcters)" % len(doc)
    baix = doc[:3000].lower()
    if "<title" not in baix:
        return "la pàgina no comença pel <title>"
    for marca in ('class="maintabs"', 'id="view-forecast"', 'id="view-world"'):
        if marca not in doc:
            return "hi falta %s" % marca
    for bloc in BLOCS:
        a, b = doc.find(bloc + "_START"), doc.find(bloc + "_END")
        if a < 0 or b < 0 or b < a:
            return "hi falta el bloc de dades %s o no és sencer" % bloc
    if not re.search(r"(</[a-z][a-z0-9]*>|-->)\s*$", doc):
        return "la pàgina no acaba amb una etiqueta tancada (fitxer tallat?)"
    return None


def dades(doc):
    """Data de la previsió i hora de l'última consulta, per a la línia de sortida."""
    a = doc.find("WEATHER_DATA_START")
    m = re.search(r'asOf\s*:\s*"(\d{4}-\d{2}-\d{2})"', doc[a:a + 4000]) if a >= 0 else None
    b = doc.find("SPAIN_DATA_START")
    u = re.search(r'updated\s*:\s*"(\d{4}-\d{2}-\d{2} \d{2}:\d{2})"', doc[b:b + 1500]) if b >= 0 else None
    return (m.group(1) if m else None), (u.group(1) if u else None)


def llegeix(cami):
    try:
        with open(cami, encoding="utf-8", newline="") as f:
            return f.read()
    except OSError:
        return None


def publica(fitxer):
    text = llegeix(fitxer)
    if text is None:
        falla("no puc llegir el fitxer " + fitxer)
    doc = contingut(text.replace("\r\n", "\n"))
    que = comprova(doc)
    if que:
        falla(que + "; no la publico")
    # l'identificador de la tasca programada no ha de sortir del compte de Claude
    doc = re.sub(r"trig_[0-9A-Za-z]{16,}", "trig_", doc)

    # la versió canvia amb les dades de la pàgina i també amb la capçalera i el peu de l'app
    versio = hashlib.sha1((CAPCALERA + doc + PEU).encode("utf-8")).hexdigest()[:12]
    previsio, consultat = dades(doc)
    publicat = ara_madrid().isoformat()
    try:
        vell = json.loads(llegeix(VERSIO) or "{}")
    except ValueError:
        vell = {}
    if vell.get("versio") == versio and vell.get("publicat"):
        publicat = vell["publicat"]          # la mateixa pàgina: es conserva l'hora de quan es va publicar

    html = CAPCALERA + doc + PEU.replace("__VERSIO__", versio).replace("__PUBLICAT__", publicat)
    resum = "previsió del %s%s · %d bytes · versió %s" % (
        previsio or "?", (" (consultada %s)" % consultat) if consultat else "", len(html.encode("utf-8")), versio)
    if llegeix(INDEX) == html and vell.get("versio") == versio:
        print("SENSE CANVIS · " + resum)
        return
    with open(INDEX, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    with open(VERSIO, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"versio": versio, "publicat": publicat, "previsio": previsio}, f, ensure_ascii=False)
        f.write("\n")
    print("OK index.html · " + resum)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    a = sys.argv[1:]
    if len(a) == 1 and not a[0].startswith("-"):
        publica(a[0])
    else:
        print(__doc__)
        sys.exit(1)
