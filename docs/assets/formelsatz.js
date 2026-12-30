// MkDocs Material ersetzt bei interner Navigation den Inhalt ohne Seitenneustart.
(() => {
  const base = new URL("vendor/mathjax/", document.currentScript.src);
  let ready;
  let queue = Promise.resolve();

  function loadMathJax() {
    window.MathJax = {
      loader: {
        paths: {mathjax: base.href.slice(0, -1)},
        load: ["input/tex", "output/chtml", "a11y/assistive-mml"]
      },
      startup: {typeset: false},
      tex: {packages: {"[-]": ["autoload", "require"]}},
      chtml: {fontURL: new URL("output/chtml/fonts/woff-v2", base).href}
    };
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = new URL("startup.js", base).href;
      script.id = "MathJax-script";
      script.onload = () => resolve(window.MathJax.startup.promise);
      script.onerror = () => reject(new Error("MathJax konnte nicht geladen werden."));
      document.head.append(script);
    });
  }

  function render() {
    const formulas = Array.from(document.querySelectorAll("article .arithmatex"));
    if (!formulas.length && !ready) return;
    queue = queue.then(async () => {
      // Während des Ladens kann der Nutzer bereits weitergeblättert haben.
      if (!ready && !formulas.some(node => node.isConnected)) return;
      ready ??= loadMathJax();
      await ready;
      const engine = window.MathJax;
      engine.typesetClear();
      const current = formulas.filter(node => node.isConnected && !node.querySelector("mjx-container"));
      if (!current.length) return;
      await engine.typesetPromise(current);
      // Material entfernt beim Seitenwechsel dynamische Elemente aus dem Kopf.
      // Die CHTML-Regeln für bisher verwendete Zeichen müssen erhalten bleiben.
      const style = document.head.querySelector("#MJX-CHTML-styles");
      if (style) document.body.append(style);
    }).catch(error => console.error("Formelsatz", error));
  }

  if (typeof document$ !== "undefined") document$.subscribe(render);
  else render();
})();
