**Nederlands** · [English](INSTALL.en.md) · [README](README.md)

# Frame TV Moments installeren op je NAS

In zeven stappen staat de app op je NAS en toont Samsung The Frame je eerste collage. Daarna doet de NAS het werk. Je computer mag uit.

[1. Voorbereiden](#1-voorbereiden) · [2. Bestanden](#2-bestanden-op-de-nas-zetten) · [3. Instellen](#3-instellingen-invullen) · [4. Starten](#4-de-app-starten) · [5. Inloggen](#5-inloggen-en-eerste-reeks-maken) · [6. Tv koppelen](#6-samsung-the-frame-koppelen) · [7. Telefoon](#7-op-je-telefoon-zetten) · [Bijwerken](#bijwerken) · [Problemen](#problemen-oplossen)

> [!IMPORTANT]
> Gebruik de app alleen op je eigen thuisnetwerk en zet geen poort open naar internet. De gewone verbinding (`http://`) is niet versleuteld.

## 1. Voorbereiden

Zorg dat je dit hebt:

- [ ] Een NAS met Docker en Compose v2 of nieuwer. Op een UGREEN-NAS installeer je **Docker** via het App Center.
- [ ] Het **IP-adres van je NAS**, bijvoorbeeld `192.168.1.100`. Je vindt het in je router of bij de netwerkinstellingen van de NAS.
- [ ] Het **IP-adres van je tv**, bijvoorbeeld `192.168.1.50`. Je vindt het bij de netwerkstatus van de tv of in je router.
- [ ] Een map met foto's, of een [gedeeld album](docs/gebruik.md#gedeelde-albums) van iCloud of Google Foto's.

Geef de NAS en de tv in je router een vast IP-adres. Anders kan de koppeling later wegvallen.

Kies hoe je de app wilt installeren:

| | A. Kant-en-klare image | B. Zelf bouwen |
| --- | --- | --- |
| Compose-bestand | `compose.image.yaml` | `compose.yaml` |
| Wat doet de NAS? | Downloadt de app van GitHub | Bouwt de app uit de bestanden, dat duurt de eerste keer langer |
| Aanmelden bij GitHub | Ja, zolang de image privé is | Nee |
| Bijwerken | Project opnieuw implementeren | Bestanden vervangen en opnieuw bouwen |

Wil je zo min mogelijk instellen, kies dan B. Wil je later gemakkelijk bijwerken, kies dan A.

## 2. Bestanden op de NAS zetten

1. Download de [ZIP van dit project](https://github.com/Dylan2531/frame-tv-moments/archive/refs/heads/main.zip) en pak die uit. Zolang het project privé is, moet je bij GitHub zijn ingelogd.
2. Zet de inhoud op je NAS in een eigen map, bijvoorbeeld `docker/frame-tv-moments`. Het volledige pad is dan vaak `/volume1/docker/frame-tv-moments`.
3. Maak in die map drie lege mappen als ze er nog niet zijn:

| Map | Wat komt erin? | Rechten voor de app |
| --- | --- | --- |
| `photos` | Je eigen foto's. Laat leeg als je een gedeeld album gebruikt | Lezen |
| `data` | Instellingen, aanmelding en albumlinks | Lezen en schrijven |
| `output` | De gemaakte 4K-collages | Lezen en schrijven |

Submappen in `photos` kun je in de app als album kiezen. Wil je een bestaande fotomap gebruiken, vervang dan in het compose-bestand `./photos` door het volledige pad en laat `:/app/photos:ro` staan. Door `ro` kan de app niets aan je foto's veranderen.

## 3. Instellingen invullen

Kopieer `.env.example` naar `.env`, in dezelfde map als het compose-bestand. Vul daarin deze vier waarden in:

```ini
NAS_IP=192.168.1.100
FRAME_PASSWORD=
PUID=1000
PGID=1000
```

| Waarde | Wat vul je in? |
| --- | --- |
| `NAS_IP` | Het IP-adres van je NAS, niet dat van de tv |
| `FRAME_PASSWORD` | Een nieuw, willekeurig wachtwoord van 20 of meer letters en cijfers. Minder dan 14 tekens werkt niet |
| `PUID` en `PGID` | De nummers van de NAS-gebruiker die bij de mappen mag |

`PUID` en `PGID` vind je door via SSH in te loggen op de NAS en `id` te typen. Bij `uid=1000(naam) gid=10(admin)` vul je `1000` en `10` in. Geef die gebruiker de rechten uit de tabel bij stap 2.

Bestanden die met een punt beginnen zijn vaak verborgen. Op een Mac maak je ze zichtbaar met Cmd + Shift + punt.

## 4. De app starten

Kies de Docker-app van je NAS of SSH. Beide geven hetzelfde resultaat.

### Via de Docker-app van UGREEN

1. **Alleen bij route A:** meld de NAS eerst één keer aan bij GitHub. Zie [hieronder](#route-a-aanmelden-bij-github).
2. Open **Docker → Project** en kies **Create** (maken).
3. Geef het project een naam, bijvoorbeeld `frame-tv-moments`, en kies als opslagpad de map uit stap 2.
4. Plak de inhoud van `compose.image.yaml` (route A) of `compose.yaml` (route B) in het tekstvak.
5. Leest de Docker-app je `.env` niet, vul de waarden dan rechtstreeks in. Vervang elk stuk van `${` tot en met `}`:

   ```yaml
       user: "1000:10"
       environment:
         FRAME_DEFAULT_SOURCE: icloud
         FRAME_PASSWORD: "jouw-eigen-wachtwoord"
       ports:
         - "192.168.1.100:8787:8080"
   ```

6. Kies **Deploy** (implementeren) en wacht tot de container bij **Docker → Container** als actief staat.

De knopnamen kunnen per versie en taal verschillen.

### Via SSH

Ga naar de projectmap en start de app. Op sommige systemen moet er `sudo` voor.

```bash
cd /volume1/docker/frame-tv-moments

# Route A: kant-en-klare image
docker compose -f compose.image.yaml up -d --wait

# Route B: zelf bouwen
docker compose up -d --build --wait
```

Gebruik één van de twee. Controleer daarna met `docker compose ps` of de status **healthy** is.

### Route A: aanmelden bij GitHub

De image `ghcr.io/dylan2531/frame-tv-moments` is privé. De NAS moet daarom één keer inloggen met een GitHub-account dat er toegang toe heeft.

1. Maak op GitHub een [classic token](https://github.com/settings/tokens) met alleen het recht `read:packages`.
2. Log via SSH in op de NAS en voer dit uit, met je eigen GitHub-naam:

   ```bash
   sudo docker login ghcr.io -u JOUW-GITHUB-NAAM
   ```

3. Plak de token als er om een wachtwoord wordt gevraagd.

Het is nog niet bevestigd dat de Docker-app van UGREEN deze aanmelding overneemt. Krijg je daar een melding over toegang, start route A dan ook via SSH, met `sudo`.

## 5. Inloggen en eerste reeks maken

1. Open `http://NAS-IP:8787` in je browser, dus bijvoorbeeld `http://192.168.1.100:8787`.
2. Log in met het wachtwoord uit `FRAME_PASSWORD`.
3. Ga naar **Instellingen → Foto's** en kies je fotobron:
   - **Map op de NAS** voor de foto's in `photos`.
   - **Gedeelde albums** voor iCloud of Google Foto's. Kies **Albums beheren**, geef het album een naam en plak de openbare link. Vink het daarna aan. [Zo maak je die link](docs/gebruik.md#gedeelde-albums).
4. Kies bij **Instellingen → Collage** een lay-out.
5. Klik op **Opslaan en reeks maken**.

Begin met een klein album van 8 tot 12 foto's. Zie je de collages bij **Fotoreeks**, dan werkt de installatie.

## 6. Samsung The Frame koppelen

1. Zet de tv aan en zorg dat hij op hetzelfde netwerk zit als de NAS.
2. Synchroniseert een ander programma of Home Assistant al foto's naar deze tv, zet dat dan eerst uit.
3. Ga in de app naar **Instellingen → Televisie** en vul het IP-adres van de tv in. **Zoeken** kan ook, maar werkt niet op elk Docker-netwerk.
4. Klik op **Televisie koppelen** en **sta het verzoek op de tv toe**. Doe dat binnen 45 seconden.
5. Klik op **Verbinding testen**.
6. Zet de tv in Art Mode en kies bij **Fotoreeks** voor **Nu synchroniseren**.
7. Kies een **Wisseltijd op de tv** en klik op **Toepassen**.

Vanaf nu werkt de app de tv vanzelf bij zodra die in Art Mode staat. Alleen **Nu tonen op tv** kan de tv aanzetten of onderbreken wat er speelt. Daarvoor vul je bij **Meer opties** het MAC-adres van de tv in.

De app bedient één tv per installatie.

## 7. Op je telefoon zetten

Je telefoon moet de NAS kunnen bereiken, dus gebruik de wifi thuis.

| Telefoon | Zo doe je het |
| --- | --- |
| iPhone | Open het adres in Safari → **Deel** → **Zet op beginscherm** → laat **Open als webapp** aan |
| Android | Open het adres in Chrome → menu → **Toevoegen aan startscherm** |

Op Android krijg je via `http://` meestal een snelkoppeling in Chrome. Voor een echte app is HTTPS nodig.

<details>
<summary><strong>Optioneel: HTTPS met Tailscale</strong></summary>

Met [Tailscale](https://tailscale.com/docs/features/tailscale-serve) krijgt de app een eigen HTTPS-adres dat alleen op jouw apparaten werkt, ook buitenshuis. Elke telefoon heeft de Tailscale-app nodig. De naam `frame-tv` met je tailnetnaam komt in openbare certificaatlijsten te staan. De app zelf blijft afgeschermd.

1. Zet in de [Tailscale-console onder DNS](https://login.tailscale.com/admin/dns) **MagicDNS** en **HTTPS Certificates** aan.
2. Maak de map `tailscale/state` naast het compose-bestand.
3. Voeg de service `tailscale` uit `compose.https.yaml` toe aan je project. Via SSH kan dat zo:

   ```bash
   # Route A
   docker compose -f compose.image.yaml -f compose.https.yaml up -d
   # Route B
   docker compose -f compose.yaml -f compose.https.yaml up -d
   ```

4. Open het logboek van de container `tailscale` en volg binnen een uur de link `https://login.tailscale.com/…`.
5. Zet bij [Machines](https://login.tailscale.com/admin/machines) voor `frame-tv` **Disable key expiry** aan. Anders moet je later opnieuw aanmelden.
6. Open op je telefoon, met Tailscale aan, `https://frame-tv.JOUW-TAILNET.ts.net` in Chrome. Log in en kies bij **Instellingen → App** voor **App installeren**.

Deel de map `tailscale/state` nooit en bewaar hem bij een update. Een andere HTTPS-proxy met een geldig certificaat werkt ook, als die `X-Forwarded-Proto: https` meestuurt.

</details>

## Bijwerken

Maak eerst een kopie van de hele projectmap. Bewaar bij elke update `.env`, `photos`, `data`, `output` en `tailscale/state`.

| Route | Zo werk je bij |
| --- | --- |
| **A. Image** | Kies **Deploy** bij je project, of voer `docker compose -f compose.image.yaml up -d --wait` uit. De nieuwste versie wordt opgehaald |
| **B. Zelf bouwen** | Vervang de app-bestanden door die uit de nieuwe ZIP en voer `docker compose up -d --build --wait` uit |

Bij route B bouwt een Docker-app niet altijd opnieuw. Zie je na het bijwerken nog de oude versie, zet dan `pull_policy: build` onder `build: .` in je compose-bestand en implementeer opnieuw. Heb je eigen waarden in `compose.yaml` gezet, bewaar dan je eigen versie.

**Terug naar een eerdere versie:** zet bij route A in plaats van `latest` de volledige commitcode van die versie neer. Bij route B zet je je kopie terug en bouw je opnieuw.

## Verwijderen

Ontkoppel eerst de tv bij **Instellingen → Televisie**. De collages op de tv blijven staan en verwijder je daar zelf. Stop daarna het project met `docker compose down`, met `-f compose.image.yaml` erbij voor route A, of in de Docker-app. Bewaar je originele foto's voordat je de projectmap verwijdert.

## Problemen oplossen

Kijk eerst in het logboek van de container, via de Docker-app of met `docker compose logs --tail 50`.

| Wat zie je? | Wat kun je doen? |
| --- | --- |
| De container start steeds opnieuw | Controleer of het wachtwoord minstens 14 gewone tekens heeft. Controleer daarna of `PUID` en `PGID` mogen schrijven in `data` en `output` |
| De pagina opent niet | Controleer `NAS_IP` en gebruik poort 8787. Is die poort bezet, wijzig dan alleen het getal 8787 in het compose-bestand |
| Geen toegang tot de image (`denied` of `unauthorized`) | [Meld de NAS opnieuw aan](#route-a-aanmelden-bij-github) of kies route B |
| Wachtwoord vergeten | Vul een nieuw `FRAME_PASSWORD` in en implementeer het project opnieuw (`up -d`). Alleen herstarten is niet genoeg. Alle apparaten moeten dan opnieuw inloggen |
| Er verschijnen geen foto's | Controleer de map, de leesrechten en de gekozen fotobron. Open een albumlink in een privévenster om te zien of die openbaar is |
| De tv wordt niet gevonden | Zet de tv aan en vul het IP-adres zelf in |
| Koppelen lukt niet | Zet de tv echt aan, dus niet in stand-by, en sta het verzoek op de tv toe. De NAS moet de tv kunnen bereiken op poort 8001 en 8002 |
| De tv krijgt geen nieuwe collages | Zet de tv in Art Mode en klik op **Nu synchroniseren**. Bij gewoon tv-kijken wacht de app |
| Een beeld komt niet aan op de tv | De app slaat het na hooguit 45 seconden per stap over en probeert het later opnieuw. Het logboek noemt het beeld |
| De vorige reeks blijft staan | Controleer de fotobron en de limieten bij **Instellingen → Opslag** |
| Er staan andere foto's tussen | De diashow van Samsung gebruikt alles in Mijn foto's. De app laat beelden staan die hij er niet zelf op zette |

Meer uitleg over albums, opslag en netwerk staat in [Gebruiken](docs/gebruik.md).
