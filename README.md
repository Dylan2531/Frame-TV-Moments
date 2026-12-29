**Nederlands** · [English](README.en.md)

# Frame TV Moments

### Samsung The Frame TV-fotocollages, direct van je NAS

*Turn your Samsung The Frame TV into a living photo collage, straight from your NAS. [Read this page in English.](README.en.md)*

![Een collage van zes vakantiefoto's in een houten lijst aan de muur](docs/images/hero.jpg)

Frame TV Moments maakt van je eigen foto's **4K-collages voor de Art Mode van Samsung The Frame**. De app draait in Docker op je NAS, haalt foto's uit een map op die NAS of uit een gedeeld album van iCloud of Google Foto's, en zet de collages via je thuisnetwerk op de tv.

**[Installeren](INSTALL.md)** · [Gebruiken](docs/gebruik.md) · [Testen](TESTING.md) · [Wijzigingen](CHANGELOG.md)

## Waar is dit voor gemaakt?

Samsung The Frame hangt als een schilderij aan de muur. Je kunt er eigen foto's op zetten, maar dat is handwerk: foto's uitzoeken, bijsnijden, uploaden en af en toe vervangen. Daardoor hangen er al snel maanden dezelfde beelden.

Frame TV Moments neemt dat over. Je kiest één keer welke foto's je wilt zien en hoe de collages eruitzien. Daarna zorgt je NAS elke dag voor een nieuwe reeks. Je hebt er geen Mac, pc, Home Assistant of los apparaat aan de tv voor nodig.

## Hoe werkt het?

```mermaid
flowchart LR
    A["Fotomap op je NAS"] --> D["Frame TV Moments<br/>in Docker op je NAS"]
    B["Gedeeld iCloud-album"] --> D
    C["Gedeeld album van Google Foto's"] --> D
    D -->|"4K-collages via je thuisnetwerk"| E["Samsung The Frame<br/>in Art Mode"]
    F["Browser op telefoon of computer"] <-->|"bekijken en instellen"| D
```

1. **Foto's kiezen.** Wijs een map aan of voeg gedeelde albums toe.
2. **Collages maken.** De NAS maakt standaard 16 collages per dag, met 2 tot 6 foto's per collage.
3. **Tonen.** Staat de tv in Art Mode, dan stuurt de NAS de nieuwe reeks erheen. Kijk je gewoon tv, dan wacht hij.

![Het hoofdscherm met de fotoreeks en de bediening van de tv](docs/images/slideshow-nl.jpg)

## Wat kan het?

### Zeven lay-outs

Kies één stijl, of **Afwisselend** voor steeds een andere. Bij elke lay-out zie je eerst een voorbeeld met je eigen foto's. Er verandert pas iets als je opslaat.

![De zeven lay-outs: Plakboek, Zwevend, Mozaïek, Vormen, Diagonaal, Blikvanger en Raster](docs/images/layouts.jpg)

### Foto voor foto wisselen

Per keer komen er één of twee nieuwe foto's in de collage. De rest blijft hangen, dus het beeld verandert rustig.

![Animatie waarin steeds één of twee foto's in een collage veranderen](docs/images/photo-by-photo.webp)

### Albums mengen

Voeg tot 30 gedeelde albums toe, van iPhone en Android door elkaar. Met een schuif per album bepaal je welk deel van de reeks eruit komt.

![Drie albums met schuifjes op 50, 35 en 15 procent](docs/images/albums-nl.jpg)

### Alle functies

| | |
| --- | --- |
| **Fotobronnen** | Map op de NAS (JPEG, PNG, WebP en HEIC), gedeelde albums van iCloud en Google Foto's |
| **Slimme keuze** | Nieuwe foto's eerst, daarna foto's uit het huidige seizoen. Standaard komt elke foto hooguit één keer in een reeks |
| **Collages** | 3840 × 2160 pixels, 1 tot 6 foto's, zeven lay-outs, zes achtergronden of een kleur per seizoen |
| **Reeks** | 1 tot 60 collages, elke 1 tot 168 uur vernieuwd en ruim vooraf klaargezet |
| **Tv** | Automatisch bijwerken in Art Mode, wisseltijd van 30 seconden tot 7 dagen, willekeurige volgorde |
| **Visite** | Toon tijdelijk 1 tot 60 gekozen foto's of een ander album, en ga daarna terug naar je gewone reeks |
| **Telefoon** | Werkt in de browser en kan op je beginscherm, in het Nederlands en Engels |
| **Opslag** | Instelbare limieten en automatisch opruimen |

![De app op een telefoon: fotoreeks, albums en lay-outs](docs/images/phone-nl.jpg)

## Je foto's blijven van jou

- De app verandert of verwijdert je originele foto's niet. De fotomap is alleen-lezen gekoppeld.
- Collages maken en de tv bedienen gebeurt volledig binnen je thuisnetwerk. Er zijn geen statistieken en geen accounts bij derden.
- Alleen voor gedeelde albums maakt de app verbinding met Apple of Google. Iedereen met de link van zo'n album kan het bekijken.
- Op de tv verwijdert de app alleen beelden die hij er zelf op heeft gezet.

## Wat heb je nodig?

- Een **Samsung The Frame** met Art Mode, op hetzelfde netwerk als je NAS
- Een **NAS met Docker en Compose v2**, met een Intel-, AMD- of 64-bits ARM-processor. De handleiding beschrijft een UGREEN-NAS. Andere merken met Docker kunnen ook.
- Een map met foto's of een gedeeld album

**[Naar de installatiehandleiding](INSTALL.md)**. Alleen even kijken? Dat kan zonder NAS en tv met de [testversie of de offline demo](TESTING.md).

## Wat is al getest?

| Onderdeel | Stand op 29 december 2026 |
| --- | --- |
| App, collages en bediening | Automatisch getest bij elke wijziging, op computer- en telefoonformaat |
| Draaien op een UGREEN-NAS | De app start en is bereikbaar. De kant-en-klare image is daar nog niet bevestigd |
| Samsung The Frame | Collages tonen werkt op een echte The Frame uit 2024. Oude collages opruimen, wisseltijden en willekeurige volgorde zijn alleen met een nagebootste tv getest |
| iCloud-album | Foto's laden met een echt album. Meerdere albums mengen is met nagemaakte albums getest |
| Google Foto's | Getest met één echt openbaar album van vijf foto's, nog niet vanaf een NAS |
| Beginscherm en HTTPS via Tailscale | Nog niet op echte telefoons getest |

Apple, Google en Samsung bieden geen officiële koppeling voor dit gebruik. Een wijziging bij hen kan een update van de app vereisen.

## Voor ontwikkelaars

De server is geschreven in Python met alleen Pillow en pillow-heif als extra pakketten. De webpagina is gewone HTML en JavaScript zonder externe bestanden.

| Bestand | Functie |
| --- | --- |
| `server.py`, `index.html`, `login.html`, `sessions.py` | Webserver, planning, bediening en aanmelden |
| `gallery.py`, `designs.py` | Foto's kiezen en collages maken |
| `icloud.py`, `gphotos.py` | Gedeelde albums lezen |
| `frame_tv.py`, `art_protocol.py` | Rechtstreekse koppeling met The Frame |
| `run_local.py`, `local_net.py` | Opstarten en netwerktoegang beperken |
| `storage.py` | Opslaglimieten en opruimen |
| `app.webmanifest`, `sw.js`, `icon-*.png` | App op je beginscherm |
| `Dockerfile`, `compose*.yaml`, `.env.example`, `tailscale/` | Docker-installatie |
| `package_nas.py` | Maakt een ZIP met alleen de installatiebestanden |
| `test_*.py`, `*-test.cjs`, `check.py`, `demo.py`, `offline.*`, `Mac/` | Tests, testbeelden en demo |

## Licentie

De code valt onder de [MIT-licentie](LICENSE): je mag hem gebruiken, aanpassen en delen als je de licentietekst erbij laat. De voorbeeldfoto's vallen daar niet onder, die hebben [CC BY 2.0](docs/images/CREDITS.md).

Bij het bouwen worden losse onderdelen gedownload met een eigen licentie: Python (PSF), Pillow (MIT-CMU) en pillow-heif. Het pakket van pillow-heif bevat libheif en libde265 (LGPLv3) en x265 (GPLv2). Verspreid je zelf een gebouwde image, houd je dan ook aan die licenties.

## Over de beelden en merken

De schermafbeeldingen tonen de echte app met voorbeeldfoto's. De gekoppelde tv, de albumnamen en de aantallen per album zijn nagebootst en de lijst om de bovenste collage is getekend. [Makers van de foto's](docs/images/CREDITS.md).

Dit is een onafhankelijk project, niet gemaakt of goedgekeurd door Samsung, Apple, Google of UGREEN. Samsung en The Frame zijn merken van Samsung Electronics.
