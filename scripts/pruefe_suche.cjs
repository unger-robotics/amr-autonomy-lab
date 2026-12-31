// Browsertest nach "mkdocs build --strict". Benötigt Node 20+ und Playwright mit Chrome.
// node scripts/pruefe_suche.cjs <site-Verzeichnis> <Basis-URL mit abschließendem />
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const verzeichnis = process.argv[2];
const basis = process.argv[3];
const feld = '[data-md-component="search-query"]';
const marke = 'article mark[data-amr-treffer]';
const probe = "amrnetzprobe97163";

async function suche(page, text) {
  const input = page.locator(feld);
  await input.fill(text);
  await input.press("End"); // Material wertet keyup aus.
}

async function pruefen(page, quelle, ziel, begriff) {
  const antwort = await page.goto(basis + quelle, { waitUntil: "load" });
  assert.equal(antwort.status(), 200);
  await page.waitForFunction(() => window.document$ !== undefined);
  const input = page.locator(feld);
  assert.equal(await input.getAttribute("name"), null);
  const footer = await page.locator("footer a").evaluateAll(links => links.map(a => a.href));
  for (const weg of ["impressum", "datenschutz#amr"]) {
    assert.ok(footer.includes("https://www.messlabor.cloud/" + weg));
  }
  await page.waitForFunction(() => document.querySelector(".md-search-result__meta")?.textContent.includes("Suchbegriff"));
  await input.click();
  await suche(page, probe);
  await page.waitForFunction(() => document.querySelector(".md-search-result__meta")?.textContent.includes("Keine Suchergebnisse"));
  // Der Index findet auch Teiltreffer. So folgt die eindeutige Probe dem Klick.
  await suche(page, begriff + " " + probe);
  const link = page.locator('.md-search-result__link[href="' + basis + ziel + '"]').first();
  await link.waitFor({state: "attached"});
  assert.ok(await page.locator(".md-search-result__link").evaluateAll(
    links => links.every(a => !a.search && a.origin === location.origin)
  ));
  await link.click();
  await page.waitForURL(url => url.pathname === new URL(basis + ziel).pathname);
  await page.locator(marke).first().waitFor({ state: "attached" });
  const result = await page.evaluate(sel => ({
    pfad: location.pathname,
    sauber: !location.search && !location.hash.includes("amr-suche="),
    treffer: document.querySelectorAll(sel).length,
    beispiel: document.querySelector(sel)?.textContent,
  }), marke);
  assert.ok(result.sauber);
  assert.equal(result.beispiel.toLowerCase(), begriff.toLowerCase());
  return { quelle, ziel, begriff, treffer: result.treffer };
}

// Das Fragment muss bereits vor der Sprungsteuerung verschwinden.
// Der normale Klick und der neue Tab sollen denselben Abschnitt erreichen.
async function abschnitt(kontext, neuerTab, langsam = false) {
  const page = await kontext.newPage();
  if (langsam) {
    await page.setViewportSize({ width: 390, height: 900 });
    // Bei verzögertem Artikelwechsel darf die alte Scrollposition nicht gewinnen.
    await page.route(basis + "dashboard/", async route => {
      await new Promise(resolve => setTimeout(resolve, 500));
      await route.continue();
    });
  }
  await page.goto(basis);
  await page.waitForFunction(() => document.querySelector(".md-search-result__meta")?.textContent.includes("Suchbegriff"));
  if (langsam) await page.locator('header label.md-header__button[for=__search]').tap();
  else await page.locator(feld).click();
  await suche(page, "Lidar " + probe);
  const link = page.locator('.md-search-result__link[href*="dashboard/#"]').first();
  const ziel = new URL(await link.getAttribute("href"), basis);
  await link.evaluate(a => {
    const details = a.closest("details");
    if (details) details.open = true;
  });
  let artikel = page;
  if (neuerTab) {
    [artikel] = await Promise.all([
      kontext.waitForEvent("page"),
      link.click({ modifiers: ["ControlOrMeta"] }),
    ]);
  } else if (langsam) {
    await link.tap();
  } else {
    await link.click();
  }
  await artikel.waitForURL(ziel.href);
  await artikel.locator(marke).first().waitFor({ state: "attached" });
  await artikel.waitForFunction(hash => {
    const y = document.getElementById(hash.slice(1))?.getBoundingClientRect().top;
    return y >= document.querySelector("header").getBoundingClientRect().bottom && y < innerHeight;
  }, ziel.hash);
  const start = new URL(await artikel.evaluate(() => window.startadresse));
  assert.equal(start.search, "");
  assert.equal(start.hash.includes(probe), neuerTab);
  assert.equal(artikel.url(), ziel.href);
  assert.equal((await artikel.locator(marke).first().textContent()).toLowerCase(), "lidar");
  await artikel.reload();
  await artikel.waitForFunction(() => window.document$ !== undefined);
  assert.equal(await artikel.locator(marke).count(), 0);
  if (neuerTab) await artikel.close();
  await page.close();
}

async function testen() {
  assert.ok(basis.endsWith("/"));
  const dateien = fs.readdirSync(verzeichnis, {recursive: true});
  const seiten = dateien.filter(f => /(^|\/)(404|index)\.html$/.test(f))
    .map(f => f.replace(/index\.html$/, "")).sort();
  const index = JSON.parse(fs.readFileSync(path.join(verzeichnis, "search/search_index.json")));
  // Jede Seite dient als Einstieg und jedes Dokument im Index auch als Ziel.
  const titel = new Map(index.docs.filter(d => !d.location.includes("#")).map(d => [d.location, d.title]));
  const ziele = [...titel.keys()].sort();
  for (const ziel of ["nutzungsrechte/", "drittlizenzen/"]) {
    assert.ok(titel.has(ziel), `Rechteseite fehlt im Suchindex: ${ziel}`);
  }
  assert.deepEqual(ziele, seiten.filter(p => p !== "404.html"));
  const browser = await chromium.launch({channel: "chrome", chromiumSandbox: true});
  const fehler = [], ergebnisse = [], anfragen = [];
  try {
    const kontext = await browser.newContext({locale: "de-DE", hasTouch: true, viewport: {width: 1280, height: 900}});
    kontext.setDefaultTimeout(8800);
    kontext.on("weberror", e => fehler.push(e.error().message));
    kontext.on("request", r => {
      const url = new URL(r.url());
      const ref = r.headers().referer || "";
      anfragen.push([r.resourceType(), url.pathname]);
      if (!r.url().startsWith(basis) || url.search || r.method() !== "GET" || r.postData()
          || ref.includes("?") || ref.includes("amr-suche=") || (r.url() + JSON.stringify(r.headers())).toLowerCase().includes(probe)) {
        fehler.push("Unerwartete Anfrage " + r.method() + " " + r.url());
      }
    });
    kontext.on("response", r => {
      if (r.status() >= 400) fehler.push(r.status() + " " + r.url());
    });
    await kontext.exposeBinding("meldeSpeicher", (_, name) => fehler.push(name));
    await kontext.addInitScript(() => {
      window.startadresse = location.href;
      for (const name of ["localStorage", "sessionStorage", "indexedDB", "caches"]) {
        const d = Object.getOwnPropertyDescriptor(window, name);
        if (d?.configurable && d.get) Object.defineProperty(window, name, {
          ...d, get() { window.meldeSpeicher(name); return d.get.call(window); }
        });
      }
    });

    let nummer = 0;
    async function durchlauf() {
      const page = await kontext.newPage();
      while (nummer < seiten.length) {
        const i = nummer++;
        const quelle = seiten[i];
        const ziel = ziele[(i + 2) % ziele.length];
        // Im SLAM-Titel steht das längste Wort direkt hinter einer Klammer.
        const begriff = ziel === "ros2/slam/" ? "SLAM" : titel.get(ziel).match(/[\p{L}\p{N}]+/gu).sort((a, b) => b.length - a.length)[0];
        try {
          ergebnisse.push(await pruefen(page, quelle, ziel, begriff));
        } catch (e) {
          fehler.push(quelle + " → " + ziel + " " + e.message.slice(0, 260));
          if (fehler.length >= 4) break;
        }
      }
      await page.close();
    }
    await Promise.all([durchlauf(), durchlauf()]);
    await abschnitt(kontext, false);
    await abschnitt(kontext, true);
    await abschnitt(kontext, false, true);
    assert.equal((await kontext.cookies()).length, 0);
    console.log(JSON.stringify({version: browser.version(), seiten: ergebnisse.length,
      abrufe: anfragen.length, abschnitt: ["intern", "neuer Tab", "Touch mit Verzögerung"], fehler, ergebnisse}, null, 2));
    assert.deepEqual(fehler, []);
    assert.equal(ergebnisse.length, seiten.length);
    assert.deepEqual([...new Set(ergebnisse.map(e => e.ziel))].sort(), ziele);
  } finally {
    await browser.close();
  }
}
testen().catch(e => { console.error(e); process.exitCode = 1; });
