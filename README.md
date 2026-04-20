# Efteling Actiefoto CLI

**Unofficial Python client + CLI voor het ophalen van je eigen Efteling
DigiPass foto's en video's.**

<p align="center">
  <img src="docs/screenshots/cli-list.png" alt="Efteling CLI - list command" width="760">
</p>

> **Disclaimer**  
> Dit project is niet gelieerd aan, onderschreven door of gesponsord door
> Efteling B.V. of Pomvom. Gebruik het uitsluitend met je **eigen**
> account en binnen de voorwaarden van Efteling. Reverse-engineerd uit
> de Efteling APK; kan op elk moment stoppen met werken als de app/API
> verandert.

---

## Features

- Login via AWS Cognito (zoals de echte app)
- Alle gelinkte DigiPassen ophalen
- Foto's + video's per attractie / bezoekdag oplijsten
- Thumbnails downloaden naar lokale mappen (per bezoekdag gesorteerd)
- Metadata exporteren naar JSON
- Interactief menu + losse CLI-commando's

---

## Screenshots

### Overzicht van je media (`list`)

<p align="center">
  <img src="docs/screenshots/cli-list.png" alt="list command" width="760">
</p>

### Thumbnails downloaden (`download`)

<p align="center">
  <img src="docs/screenshots/cli-download.png" alt="download command" width="760">
</p>

### Interactief menu

<p align="center">
  <img src="docs/screenshots/cli-interactive.png" alt="interactive mode" width="760">
</p>

---

## Beperking: originele kwaliteit

Zonder een **betaalde, actieve Digital Photo Pass** krijg je uitsluitend
de thumbnail (~10-20 KB JPEG). Er is geen client-side bypass: de
originele foto/video wordt server-side alleen vrijgegeven als je account
die rechten heeft. Met een actieve DigiPass krijg je via dezelfde client
automatisch de hi-res bestanden.

---

## Installatie

```bash
git clone https://github.com/TnkrrGit/Efteling-ActieFotoCLI.git
cd Efteling-ActieFotoCLI
pip install -r requirements.txt
```

## Credentials

Zet je Efteling login in een `.env`-file (of als environment variable):

```bash
cp .env.example .env
# bewerk .env en vul je eigen gegevens in
```

Of geef ze mee via CLI-flags:

```bash
python efteling_cli.py --user jouw@mail.nl --password xxxx list
```

De credentials worden alleen lokaal gebruikt om in te loggen; er wordt
niets extern opgeslagen of gelogd.

---

## Gebruik

```bash
# Interactief menu
python efteling_cli.py

# Overzicht tonen
python efteling_cli.py list

# Download alle thumbnails
python efteling_cli.py download
python efteling_cli.py download --dir ./mijn_fotos
python efteling_cli.py download --photo-only
python efteling_cli.py download --video-only
python efteling_cli.py download --poi symbolica

# Metadata exporteren
python efteling_cli.py export --output dump.json

# Info over 1 media-item
python efteling_cli.py info <fileId>

# Preview (zoals de QR-scan bij een attractie)
python efteling_cli.py preview <poiId> <photoId>
```

## Programmatisch gebruik

```python
from efteling_photos_client import EftelingPhotosClient

client = EftelingPhotosClient()  # pakt credentials uit env / .env
if client.login():
    for m in client.list_media():
        print(m.visit_date, m.poi_name, m.media_type,
              "DL" if m.can_download else "--")

    client.download_all("downloads")
```

---

## Project structuur

```
efteling_config.py         credentials (env) + keys
efteling_auth.py           AWS Cognito login
efteling_photos_client.py  herbruikbare client-klasse
efteling_cli.py            command-line interface
scripts/
  make_screenshots.py      genereer README-screenshots
docs/
  screenshots/             terminal-screenshots voor de README
```

## Licentie

[MIT](LICENSE) - met non-affiliation disclaimer.
