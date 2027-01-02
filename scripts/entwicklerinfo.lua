-- Nur für die Druckfassung. Dieselbe Markdown-Datei bleibt auf GitHub und in MkDocs nutzbar.
local pages = "https://unger-robotics.github.io/amr-autonomy-lab/"

function Link(link)
  -- Verweise auf die Dokumentation müssen auch aus einer heruntergeladenen PDF funktionieren.
  local path = link.target:match("^%.%./(.+)$")
  if path then
    link.target = pages .. path:gsub("%.md$", "/"):gsub("%.md#", "/#")
  end
  return link
end

function Image(image)
  if image.src == "../assets/diagramme/fahrbefehle.svg" then
    image.src = "images/fahrbefehle.pdf"
    image.attributes.width = "100%"
  end
  return image
end

function Table(tbl)
  if #tbl.colspecs == 2 then
    tbl.colspecs = {{pandoc.AlignLeft, 0.27}, {pandoc.AlignLeft, 0.73}}
  end
  return tbl
end

function Pandoc(doc)
  -- Den Seitentitel für den Titelkopf verwenden, die Kapitel eine Ebene anheben.
  assert(doc.blocks[1].t == "Header" and doc.blocks[1].level == 1, "Seitentitel fehlt")
  doc.meta.title = doc.blocks:remove(1).content
  doc.meta.subtitle = "Fahrbefehle, Entwicklungsumgebung und lokale Prüfungen"
  local blocks = pandoc.Blocks{
    pandoc.RawBlock("latex", [[\setstretch{1.12}\renewcommand{\arraystretch}{1.16}\setlength{\parskip}{3pt}]])
  }
  local first = true
  for _, block in ipairs(doc.blocks) do
    if block.t == "Header" then
      block.level = block.level - 1
      if block.level == 1 then
        -- Firmware und Veröffentlichung teilen sich die Schlussseite.
        if not first and block.identifier ~= "projektarbeit-und-veröffentlichung" then
          blocks:insert(pandoc.RawBlock("latex", [[\newpage]]))
        end
        first = false
      end
    end
    blocks:insert(block)
  end
  doc.blocks = blocks
  return doc
end
