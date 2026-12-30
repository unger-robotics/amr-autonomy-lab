# HTTPS-Setup fuer das AMR-Dashboard

## Build und Betrieb

Für den Produktionsbuild im Verzeichnis [dashboard](../dashboard/) reichen `npm ci` und `npm run build`. [Vite](../dashboard/vite.config.ts) liest das Zertifikat erst beim Start des Servers. Für `npm run dev` und den verschlüsselten Betrieb der [Bridge](../amr/scripts/dashboard_bridge.py) braucht der Pi genau dieses Dateipaar im Verzeichnis `dashboard/`.

| Datei | Zweck |
|---|---|
| `amr.local+5.pem` | Serverzertifikat |
| `amr.local+5-key.pem` | Privater Serverschlüssel auf dem Pi |

Der Container liest das Verzeichnis unter `/dashboard`. Dort nur das zusammengehörige PEM-Paar ablegen. Die Bridge sucht nach PEM-Dateien, Vite verwendet die beiden festen Dateinamen. Beide Dateien sind von Git ausgeschlossen. Zertifikate ersetzen keine Zugangskontrolle. Das Dashboard nur im abgeschotteten Labornetz betreiben.

## Zertifikat generieren

Bei einem bestehenden, gültigen Paar direkt zum [Start](#start-und-pruefung) gehen. Für die Ersteinrichtung erzeugt der Pi einen privaten Schlüssel und eine Zertifikatsanfrage (CSR). Der Mac signiert nur die Anfrage. Der private CA-Schlüssel `rootCA-key.pem` bleibt auf dem ausstellenden Mac. Für andere Geräte genügt das öffentliche CA-Zertifikat `rootCA.pem`. Siehe die [Anleitung von mkcert](https://github.com/FiloSottile/mkcert#advanced-topics).

### 1. Auf dem Pi

Die folgenden Schritte gehen vom Benutzer `pi` und dem Projekt in `~/amr-autonomy-lab` aus. Bei abweichenden Pfaden die Befehle entsprechend anpassen. Vorhandene Schlüssel und Zertifikate nicht überschreiben.

```bash
cd ~/amr-autonomy-lab/dashboard
(
  set -e
  umask 077
  test ! -e amr.local+5-key.pem
  test ! -e amr.local+5.pem
  openssl req -new -newkey rsa:2048 -noenc \
    -keyout amr.local+5-key.pem -out "$HOME/amr.csr" \
    -subj '/CN=amr.local' \
    -addext 'subjectAltName=DNS:amr.local,DNS:localhost,IP:127.0.0.1'
)
```

Der Zugriff über `amr.local` setzt funktionierendes mDNS voraus. Für direkte Zugriffe über feste IP-Adressen diese bei der Anfrage als zusätzliche `IP:…`-Einträge in `subjectAltName` aufnehmen. Die Dateinamen bleiben gleich.

### 2. Auf dem ausstellenden Mac

Bei der Ersteinrichtung `mkcert` installieren und der eigenen lokalen CA vertrauen. Bereits eingerichtete Macs können diesen Schritt überspringen.

```bash
brew install mkcert
mkcert -install
```

In einem leeren Arbeitsordner außerhalb des Repositorys die Anfrage vom eigenen Pi holen. Vor dem Signieren die angezeigten Namen prüfen.

```bash
scp pi@amr.local:amr.csr .
openssl req -in amr.csr -noout -verify -text
```

Nur für die erwarteten Namen signieren und das öffentliche Serverzertifikat zurückgeben.

```bash
mkcert -cert-file amr.local+5.pem -csr amr.csr
scp amr.local+5.pem pi@amr.local:amr-autonomy-lab/dashboard/
```

### 3. Weitere Macs

Auf dem ausstellenden Mac zeigt `mkcert -CAROOT` den Ordner der CA. Nur `rootCA.pem` auf den weiteren Mac übertragen. Vor dem Import den SHA-256-Fingerabdruck auf beiden Geräten vergleichen. Auf dem weiteren Mac das geprüfte öffentliche Zertifikat in der Schlüsselbundverwaltung für SSL als vertrauenswürdig einrichten und den Browser neu starten.

```bash
openssl x509 -in rootCA.pem -noout -fingerprint -sha256
```

## Start und Pruefung

Die Bridge beim nächsten [geordneten Start](../docs/build_and_deploy.md) mit `use_dashboard:=True` aktivieren. Vite auf dem Pi in `dashboard/` mit `npm run dev` starten. [Dashboard öffnen](https://amr.local:5173/) und im Browser die Verbindung zu `wss://amr.local:9090` prüfen. Für den Kamerastream auf `https://amr.local:8082/stream` zusätzlich `use_camera:=True` setzen.

| Symptom | Prüfung |
|---|---|
| `ENOENT` beim Vite-Start | Beide festen Dateinamen und Leserechte prüfen. Der Entwicklungsserver benötigt HTTPS. |
| Zertifikatswarnung | Hostname, Gültigkeit und Vertrauen in die ausstellende CA kontrollieren. Bei Zugriff über IP muss diese im Zertifikat enthalten sein. |
| Keine WebSocket-Verbindung oder kein Bild | Startprotokoll der Bridge und Mount prüfen. Fehlt das Zertifikatspaar, kann die Bridge auf HTTP/WS zurückfallen. Der HTTPS-Client erwartet WSS und HTTPS. |
| Mehrere Netze | Den Namen `amr.local` verwenden, sofern er im jeweiligen Netz auflösbar ist. |
