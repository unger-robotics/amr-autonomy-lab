/* Die Suche und die Trefferliste stammen aus Material. Für die Hervorhebung
 * im Artikel darf der Suchtext nie im Pfad oder in der Query stehen. */
(() => {
  "use strict";

  const feld = document.querySelector('[data-md-component="search-query"]');
  if (!feld) return;
  feld.form.addEventListener("submit", event => event.preventDefault());

  const schluessel = "amr-suche";
  const linkSelektor = '[data-md-component="search-result"] a.md-search-result__link';
  let seitenpfad = location.pathname;
  let auswahl = null;

  // B: Bei einer Dokumentnavigation übernimmt das Fragment die Übergabe.
  // Nur den Anker wiederherstellen, nie ein fremdes Navigationsziel übernehmen.
  function uebernehmen() {
    const url = new URL(location.href);
    if (!url.hash.startsWith("#" + schluessel + "=")) return false;
    const daten = new URLSearchParams(url.hash.slice(1));
    auswahl = { pfad: url.pathname, text: daten.get(schluessel).slice(0, 256) };
    const ziel = daten.get("ziel");
    url.hash = ziel && !ziel.startsWith(schluessel + "=") ? ziel : "";
    history.replaceState(history.state, "", url);
    return true;
  }
  uebernehmen();

  // Ein Sprung im selben Dokument kann auch ohne erneutes Laden erfolgen.
  window.addEventListener("hashchange", () => {
    if (!uebernehmen()) return;
    nachSeitenwechsel();
    document.getElementById(location.hash.slice(1))?.scrollIntoView();
  });

  // Begrenzte, wörtliche Suche. Sonderzeichen sind weder HTML noch RegExp-Code.
  function markieren(text) {
    const artikel = document.querySelector("article.md-content__inner");
    if (!artikel) return;
    for (const mark of artikel.querySelectorAll("mark[data-amr-treffer]")) {
      const eltern = mark.parentNode;
      mark.replaceWith(mark.textContent);
      eltern.normalize();
    }
    const woerter = text.slice(0, 256).trim().split(/\s+/).filter(Boolean).slice(0, 16);
    if (!woerter.length) return;
    const muster = woerter.sort((a, b) => b.length - a.length)
      .map(wort => wort.replace(/[.*+?^{}$()|[\]\\]/g, "\\$&")).join("|");
    const suche = new RegExp(muster, "giu");
    const walker = document.createTreeWalker(artikel, NodeFilter.SHOW_TEXT);
    const knoten = [];
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (!node.parentElement.closest("script, style, textarea, select, button, svg, mark, [hidden], [aria-hidden=true]")) {
        knoten.push(node);
      }
    }
    for (const node of knoten) {
      const inhalt = node.data;
      let pos = 0;
      const ersatz = document.createDocumentFragment();
      for (const treffer of inhalt.matchAll(suche)) {
        const mark = document.createElement("mark");
        mark.dataset.amrTreffer = "";
        mark.textContent = treffer[0];
        ersatz.append(inhalt.slice(pos, treffer.index), mark);
        pos = treffer.index + treffer[0].length;
      }
      if (pos) {
        ersatz.append(inhalt.slice(pos));
        node.replaceWith(ersatz);
      }
    }
  }

  // Nach dem Kontextmenü kann derselbe Link auch im aktuellen Tab folgen.
  const original = new WeakMap();
  function mitFragment(link) {
    if (!original.has(link)) original.set(link, link.href);
    const url = new URL(original.get(link));
    if (url.origin !== location.origin) return;
    url.hash = new URLSearchParams({
      [schluessel]: feld.value.slice(0, 256),
      ziel: url.hash.slice(1)
    }).toString();
    link.href = url.href;
  }

  for (const art of ["contextmenu", "auxclick", "dragstart"]) {
    document.addEventListener(art, event => {
      const link = event.target.closest(linkSelektor);
      if (link) mitFragment(link);
    }, true);
  }
  document.addEventListener("click", event => {
    const link = event.target.closest(linkSelektor);
    if (link && original.has(link)) link.href = original.get(link);
  }, true);

  // Material fängt interne Klicks auf <body> ab. Erst danach steht fest,
  // ob der Browser einen echten Seitenwechsel bzw. einen neuen Tab öffnet.
  document.addEventListener("click", event => {
    const link = event.target.closest(linkSelektor);
    if (!link || link.origin !== location.origin) return;
    if (!event.defaultPrevented) {
      mitFragment(link);
      return;
    }
    // A: Im selben Dokument bleibt die Auswahl im Arbeitsspeicher.
    auswahl = { pfad: link.pathname, text: feld.value, anker: link.hash };
    // Beim ersten Sprung im selben Artikel kann Material ihn nochmals ersetzen.
    // Sofort markieren und die Auswahl erst beim Dokumentwechsel verbrauchen.
    if (seitenpfad === auswahl.pfad) markieren(auswahl.text);
  });

  function nachSeitenwechsel() {
    seitenpfad = location.pathname;
    const treffer = auswahl;
    auswahl = null;
    if (treffer?.pfad !== seitenpfad) return;
    markieren(treffer.text);
    if (treffer.anker === undefined) return; // Vollständiger Abruf, der Browser springt selbst.

    // Bei langsamer Navigation kann Material noch die Scrollposition und
    // den Anker des vorigen Artikels übernehmen. Das gewählte Ziel gilt einmal.
    if (treffer.anker) {
      // Ein nativer Fragmentsprung berücksichtigt den Abstand zur Kopfzeile.
      location.replace(treffer.anker);
    } else {
      if (location.hash) history.replaceState(history.state, "", location.pathname + location.search);
      window.scrollTo({ top: 0, behavior: "instant" });
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (window.document$) window.document$.subscribe(nachSeitenwechsel);
    else nachSeitenwechsel();
  });
})();
