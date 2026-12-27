# Installatie / Installation

[Nederlands](#nederlands) · [English](#english) · [README](README.md)

## Nederlands

De NAS haalt de foto’s zelf op. Je Mac mag uitstaan. Laat Docker en de NAS draaien. Na de bouw kan de app met een lokale fotomap zonder internet werken. Voor een gedeeld album van iCloud of Google Foto’s is internet nodig. De container start na een herstart vanzelf, tenzij je hem handmatig hebt gestopt. Bewaar de map `data` met de instellingen en de geheime albumcode. De NAS leest het album bij het starten, daarna elk kwartier en bij **Nu synchroniseren**. Bij een bestaande installatie blijft de eerder gekozen bron actief tot je die wijzigt.

Maak eerst een test met 8–12 foto's, waarvan enkele staand. Je kunt de webpagina en de uitvoer bekijken voordat je de tv koppelt. De TV blijft je eigen wisseltijd gebruiken.

### Netwerk en afscherming

Bij de eerste bouw haalt Docker het Python-basisimage en de beeldbibliotheken Pillow en pillow-heif op, tenzij die lokaal beschikbaar zijn. Daarna draait één Linux-container. Gebruik de meegeleverde startopdracht. Linux moet seccomp en libseccomp.so.2 ondersteunen. De container stopt als de filter niet kan worden geladen.

- De webinterface gebruikt alleen meegeleverde bestanden. De app luistert op het ingestelde NAS-adres. Publiceer poort 8787 uitsluitend op je vertrouwde netwerk.
- Het Python-app-proces krijgt een vooraf gemaakte luistersocket. Linux blokkeert het aanmaken van nieuwe netwerksockets en zelfstandig verbinden vóór de beeldbibliotheken worden geladen. Een klein proces met alleen de Python-standaardbibliotheek opent de toegestane verbindingen.
- De tv gebruikt een privé-IPv4-adres, TCP 8001 en 8002 en de door de tv aangewezen lokale overdrachtspoort. Na de eerste koppeling wordt de certificaatvingerafdruk gecontroleerd. Bij een gewijzigd certificaat ontkoppel je de tv en controleer je het adres voordat je opnieuw koppelt. Apparaatdetectie gebruikt lokale SSDP-multicast en Wake-on-LAN gebruikt UDP 9.
- Bij een gedeeld iCloud-album of visitealbum gebruikt de NAS DNS en HTTPS voor Apple-albuminformatie, downloadadressen, miniaturen en foto's. Voor een album van Google Foto’s gebruikt de NAS alleen photos.app.goo.gl, photos.google.com en lh3.googleusercontent.com. De toegestane hosts en API-paden staan in `local_net.album_url`. HTTP, andere bestemmingen, omleidingen en automatische proxyinstellingen zijn geblokkeerd. Wijzigingen bij Apple of Google kunnen een aanpassing van deze lijst vereisen.
- De app heeft geen externe weerfunctie, statistiekdienst of online tv-bediening. Het procesfilter is geen firewall voor de hele NAS of tv. Het netwerkproces zelf heeft internettoegang. Gebruik voor onafhankelijk netwerktoezicht ook de firewall van je eigen netwerk.

### Bijwerken en terugzetten

Maak voor een update een reservekopie van de volledige installatie. Controleer of de kopie leesbaar is. Bij problemen stop je de nieuwe versie, herstel je de vorige versie met de bijbehorende instellingen en uitvoer en bouw je opnieuw.

Behoud bij een update de bestaande projectmap en volumes. De voorbeeldpaden hieronder gelden voor nieuwe installaties. Stop de container, vervang alleen de bronbestanden en bouw opnieuw met docker compose up -d --build. Bewaar je eigen .env, photos, data en output. Er is geen externe hosting nodig.

### Kant-en-klare image
GitHub bouwt en test bij elke wijziging op `main` een image voor Intel en ARM: `ghcr.io/dylan2531/frame-tv-moments:latest`. Gebruik `compose.image.yaml` in plaats van `compose.yaml`; de NAS bouwt dan niets meer. Implementeer het project opnieuw om de nieuwste image op te halen. Terugzetten kan door `latest` te vervangen door de volledige commitcode van een eerdere versie. Een privé-image vereist eenmalig aanmelden bij ghcr.io met een GitHub-token met `read:packages`.

### Rechtstreeks vanaf een openbaar iCloud-album
Maak in Apple Foto’s een apart gedeeld album, bijvoorbeeld Frame TV. Schakel in de albumdetails de openbare website in of kies de openbare weblink die zonder Apple-login in een privévenster te bekijken is. Een privé-uitnodiging of tijdelijke link naar losse foto's is hiervoor ongeschikt. Iedereen met de openbare link kan meekijken. Plak de link uitsluitend in de eigen beveiligde beheeromgeving. Gebruik bij voorkeur HTTPS via je eigen reverse proxy, want de ingebouwde HTTP-server versleutelt het verkeer niet.

Kies Instellingen → Foto’s → Fotobron → Gedeelde albums → Album toevoegen. Geef het album een naam, bijvoorbeeld Kids of Alle reizen, en plak de link. Vink daarna één of meer albums aan en klik op Opslaan en reeks maken. Bij meer dan één album bepaal je met de schuifjes welk deel van de foto's uit elk album komt. Op 0% doet een album niet mee. Een foto komt hooguit één keer in een reeks, dus een klein album kan zijn deel niet altijd halen. De andere albums vullen dan aan. Via Albums beheren wijzig je de naam of verwijder je een album. Is een van de gekozen albums tijdelijk onbereikbaar, dan blijft de vorige reeks staan tot de ingestelde tijd voor een nieuwe reeks om is. Ondersteunde vormen zijn photos.icloud.com/shared/album/… en www.icloud.com/sharedalbum/#… . De NAS heeft internet nodig, geen Mac of Apple-wachtwoord. De eerste download kan lang duren. Elke 15 minuten wordt opnieuw gekeken. De Apple-koppeling gebruikt ongedocumenteerde interfaces. Live werking is nog te testen. Een leeg of onbereikbaar album behoudt de laatste reeks, ook na intrekken van een link. Opslagbeheer regelt de bewaartermijn van downloads.

### Gedeeld album van een Android-toestel
Open het album in Google Foto’s, kies Delen en maak of kopieer de link. Kies in de app bij Album toevoegen voor Android (Google Foto’s) en plak de link. Ondersteunde vormen zijn photos.app.goo.gl/… en photos.google.com/share/…?key=… . Een Google-account is niet nodig, maar delen via een link moet aanstaan. Iedereen met de link kan het album bekijken. Mengen, seizoenen en visite werken hetzelfde als bij iCloud. Video’s worden overgeslagen. Google biedt hiervoor geen officiële koppeling, dus een wijziging bij Google kan een update van de app vereisen.

### Albumlinks en cache
De geheime linkcodes staan lokaal in data/albums.json. Een link uit een eerdere versie (data/album.key) wordt automatisch overgenomen. Verwijder een album via Albums beheren om de verbinding te stoppen. De cache in data/icloud blijft dan bestaan. Gebruik zo nodig Cache leegmaken en controleer ook de uitvoer, previews en tv. Schakel het openbaar delen apart uit bij Apple of Google. Deel de map data nooit. Gebruik voor openbare broncode alleen de bestanden uit de schone distributie. Kies voor publicatie zelf een passende licentie.

### Slimme fotoselectie
Foto’s uit dit seizoen eerst staat standaard aan en werkt los van achtergrondkleur. Winter is december t/m februari, lente maart t/m mei, zomer juni t/m augustus, herfst september t/m november. Voor lokale bestanden gebruikt de app EXIF-gegevens of een datum in de bestandsnaam. Bij gedeelde albums gebruikt de app de datum uit de albuminformatie van Apple of Google. Datumloze foto's kunnen aanvullen. Het systeem herkent geen sneeuw of strand en gaat uit van Nederlandse seizoenen.

Met de seizoensvoorkeur aan krijgt iedere foto maximaal één plek per reeks. Eerst komen passende maanden uit alle jaren, met voorrang voor ongebruikte en daarna het langst geleden gekozen beelden. Foto’s van verschillende dagen krijgen waar mogelijk een eigen plaats in de collage. Daarna volgen reservemateriaal uit nabije maanden, datumloze beelden en andere seizoenen. Bij te weinig materiaal kan de laatste collage kleiner zijn. Een kleine wintercollectie kan dagelijks terugkomen. Bij voldoende winterbeelden blijven andere seizoenen buiten de selectie. Schakel de voorkeur uit voor een volledige rotatie van alle foto's.

## 1. NAS

Gebruik Docker met Compose v2 of nieuwer. Bouw vanuit de uitgepakte develop-map. Gebruik voor productie uitsluitend `compose.yaml`. Maak vooraf `photos`, `output` en `data` aan. Via SSH kan dat met `mkdir -p photos output data`. Gebruik eigen mappen en geef uitsluitend de benodigde rechten. Kopieer `.test` niet mee naar de NAS.

1. Pak de projectmap uit, bijvoorbeeld in /volume1/docker/Frame-TV-Moments. Gebruik nieuwe, lege mappen data en output. Voor iCloud blijft photos leeg. Je kunt later desgewenst een lokale NAS-map als bron kiezen.
2. Kopieer .env.example naar .env naast compose.yaml. Op macOS toont Cmd+Shift+punt verborgen bestanden. Vul het lokale IPv4-adres van de NAS in, niet dat van de tv. Kies een uniek willekeurig wachtwoord van 20 of meer letters en cijfers. PUID en PGID zijn de numerieke gebruiker en groep voor dit project (via SSH met id te achterhalen). Geef deze account leesrechten op photos en lees- en schrijfrechten op data en output.
3. Open Docker → Project op de NAS. Kies de uitgepakte map als projectpad en gebruik de bestaande compose.yaml inclusief .env en Dockerfile. Als de interface geen lokale builds ondersteunt, gebruik dan via SSH in die map:

       docker compose config --quiet
       docker compose up -d --build --wait
       docker compose ps
       docker compose logs --tail 50

4. Open http://IP-VAN-DE-NAS:8787 en log in met je eigen wachtwoord. De ingebouwde webserver gebruikt HTTP zonder versleuteling. Gebruik alleen op een afgeschermd, vertrouwd netwerk, liefst achter een HTTPS-proxy. Zet geen poort open naar internet. Bescherm .env en de mappen met privéfoto's. De app heeft geen toegang tot Docker of Apple-inloggegevens nodig.
5. Kies de fotobron. **Gedeelde albums** is de standaard bij een nieuwe installatie. Voeg een album toe met een naam en de openbare link. Voor lokaal gebruik kies je **Map op de NAS** en zet je foto's in `photos`.
6. Kies het maximum en de stijl. Klik op **Opslaan en reeks maken**. Controleer de voorvertoning en open een JPEG in `output` voordat je de tv koppelt. De voorvertoning toont de gegenereerde reeks. De tv-status staat bij je fotoreeks. Koppelen doe je bij **Instellingen → Televisie**.

## Inloggen en op je telefoon zetten

Je blijft 90 dagen ingelogd en elk bezoek verlengt dat. **Uitloggen** staat onderaan de fotoreeks en geldt alleen voor dat apparaat. Wijzig `FRAME_PASSWORD` en maak de container opnieuw om alle apparaten uit te loggen. Na vijf foute pogingen wacht de app een minuut.

| Telefoon | Zo zet je de app op je beginscherm | Via `http://NAS-IP:8787` |
| --- | --- | --- |
| iPhone | Safari → Deel → **Zet op beginscherm** → laat **Open als webapp** aan | Opent als app, zonder adresbalk |
| Android | Chrome → menu → **Toevoegen aan startscherm** | Meestal een snelkoppeling die in Chrome opent. Installeren als app vereist HTTPS. |

Je telefoon moet de NAS kunnen bereiken, dus gebruik de wifi thuis. Via HTTPS toont de app ook uitleg als de NAS onbereikbaar is. De telefoon bewaart geen foto's voor offline gebruik.

### HTTPS voor Android

De extra container uit `compose.https.yaml` geeft de app via [Tailscale](https://tailscale.com/docs/features/tailscale-serve) een eigen HTTPS-adres. Dat adres werkt alleen op apparaten in je eigen Tailscale-netwerk, ook buitenshuis. Elke telefoon heeft de Tailscale-app nodig. De naam `frame-tv` met je tailnetnaam komt in openbare certificaatlijsten te staan, de app zelf blijft afgeschermd.

1. Zet in de [Tailscale-console onder DNS](https://login.tailscale.com/admin/dns) **MagicDNS** en **HTTPS Certificates** aan.
2. Voeg de service `tailscale` uit `compose.https.yaml` toe aan je project, of start met `docker compose -f compose.yaml -f compose.https.yaml up -d`. De map `tailscale` staat naast `compose.yaml`.
3. Open het logboek van de container `tailscale` en volg de link `https://login.tailscale.com/…` om hem aan te melden.
4. Zet bij [Machines](https://login.tailscale.com/admin/machines) voor `frame-tv` **Disable key expiry** aan, anders moet je de container later opnieuw aanmelden.
5. Open op Android met Tailscale aan `https://frame-tv.JOUW-TAILNET.ts.net` in Chrome, log in en kies onderaan **App installeren** of in het menu **App installeren**. De eerste keer kan laden even duren door het certificaat.

Bewaar `tailscale/state` bij updates en deel die map niet. Een andere HTTPS-proxy met geldig certificaat werkt ook. Laat die `X-Forwarded-Proto: https` meesturen, dan verstuurt de browser de aanmeldcookie alleen versleuteld.

## Opslagbeheer

Open **Instellingen → Opslag**. De limieten staan bij **Limieten en opruimen instellen**. De webapp meet de logische bestandsgrootte in `data` en `output`. De vrije ruimte is de kleinste vrije ruimte die de container voor deze mappen ziet. Een NAS-quota, snapshots en de werkelijke schijfruimte kunnen hiervan afwijken.

| Instelling | Standaard | Werking |
|---|---:|---|
| Maximaal voor de app | 2.000 MB | Inclusief de oude én de nieuwe reeks tijdens het maken van collages |
| Albumdownloads | 1.000 MB | Gedownloade foto's uit de normale bron |
| Visitedownloads | 500 MB | Gedownloade foto's uit tijdelijke albums |
| Altijd vrijhouden | 2.000 MB | Ruimte die vrij moet blijven voor andere toepassingen |
| Ongebruikt bewaren | 7 dagen | Sinds het laatste gebruik voor een collage |
| Automatisch opruimen | Aan | Bij de broncontrole en als een download of collage ruimte nodig heeft |
| Visitedownloads wissen na het bezoek | Aan | Na succesvol hervatten of wisselen van visitealbum, los van automatisch opruimen |

De app leest eerst de albuminformatie. Hij downloadt beelden voor de gekozen collages wanneer nodig. De fotokiezer kan ook foto's voor zichtbare miniaturen opvragen. Deze extra beelden worden alleen in het geheugen verwerkt. De app hergebruikt geregistreerde downloads en verwijdert bij ruimtegebrek de langst ongebruikte kopieën eerst. Zet je automatisch opruimen uit, dan blijven de grenzen gelden. **Nu opruimen** past de bewaarde grenzen en termijn één keer toe. **Alle downloads wissen** vraagt bevestiging en verwijdert alle controleerbare downloads, ook die van een actief album. De huidige reeks blijft zichtbaar.

Het budget is een controle door de app, geen harde schijfquota. Als een reeks niet past, blijven de vorige collages staan. Vergroot het budget of verlaag het aantal collages. Ook één collage moet met alle benodigde bronbeelden in de cache passen. Niet-geverifieerde bestanden, bijvoorbeeld downloads uit een oudere versie, tellen mee en worden overgeslagen. Controleer deze apart. Bestanden die zijn veranderd, symbolische links en harde links worden niet door de cacheopruiming verwijderd.

Houd `photos`, `data` en `output` strikt gescheiden. Plaats eigen foto's uitsluitend in de alleen-lezen bronmap `photos`. Gebruik `data` en `output` alleen voor deze app. Bewaar ook het register `data/downloads.json` bij een verhuizing. De originele bibliotheek, Docker-images en de tv vallen buiten het budget.

## Direct bedienen

| Bediening | Wat gebeurt er? |
| --- | --- |
| **Nu synchroniseren** | Controleert meteen de opgeslagen bron. De app probeert ook bij uitgeschakelde automatische synchronisatie de reeks over te dragen als de tv al in Art Mode staat. |
| **Nu tonen op tv** | Probeert de huidige reeks te tonen vanaf de eerste collage. Kan de tv wekken en een uitzending onderbreken. |
| **Nieuwe reeks na (uur)** | Bepaalt wanneer de NAS nieuwe collages maakt. Een wijziging in het album kan dit vervroegen. De collages worden ruim van tevoren één voor één klaargezet. |
| **Wissel per keer één of twee foto’s** | De rest van de collage blijft staan. Zijn alle foto's een keer vervangen, dan volgt een nieuwe collage. Past er geen nieuwe foto in een vrije plek, dan komt die nieuwe collage eerder. De app wisselt de collages dan bij elke wisseltijd zelf, zodat de volgorde klopt. Laat de NAS aanstaan. |
| **Wisseltijd op de tv** | Bepaalt hoelang één dia op de tv blijft staan. Kies de tijd in Art Mode en klik op **Toepassen**. De tv kan zelf niet korter dan 3 minuten. Bij 30 seconden en 1 minuut wisselt de app daarom de collages. Laat de NAS daarvoor aanstaan. Tijdens het maken of overdragen van een nieuwe reeks blijft een collage langer staan. |

**Foto’s voor visite** toont 1–60 gekozen beelden als losse dia’s of collages tot je de normale reeks hervat. Vink “Maak collages van mijn selectie” aan en kies een maximum voor visite. Elke gekozen foto komt één keer aan bod. Ook na een herstart blijft de selectie actief. Hervatten maakt een nieuwe reeks met je gewone instellingen.

### Gedeeld album voor visite

Kies Foto’s voor visite → Gedeeld album. Plak de openbare albumlink van iCloud of Google Foto’s en kies eventueel collages. Album tonen gebruikt maximaal 60 unieke foto's, met de recentste bekende opnamedatums eerst. De app controleert elk kwartier op wijzigingen, of meteen via Nu synchroniseren. Via Zelf foto’s kiezen kun je daarna een vaste selectie uit dit album tonen. Normale reeks hervatten wist bij succes de tijdelijke sleutel in data/guest-album.key. Standaard worden beheerde visitedownloads dan ook opgeruimd. Stop openbaar delen apart bij Apple of Google. Iedereen met de link kan het album bekijken.

## 2. Samsung The Frame rechtstreeks koppelen

De NAS gebruikt de eigen lokale Samsung-koppeling in `art_protocol.py` en `frame_tv.py`. Home Assistant is niet nodig. Deze versie bedient één tv per installatie. Test eerst met een klein album.

1. Zet de tv aan, liefst in Art Mode. Schakel eerdere Folder Sync-automatiseringen voor deze tv uit vóór de overstap. Laat een eerdere koppeling intact tot de nieuwe is getest. Beide systemen tegelijk laten synchroniseren kan dubbele foto's opleveren.
2. Kies **Televisie koppelen**. Voer het lokale IPv4-adres van de tv in of kies **Zoeken**. Een vast DHCP-adres is handig. Automatisch zoeken gebruikt SSDP en werkt niet op ieder Docker-netwerk. Gebruik dan het IP-adres. De NAS moet de tv op TCP 8001, 8002 en de door de tv aangewezen overdrachtspoort kunnen bereiken. Houd deze poorten binnen je vertrouwde netwerk.
3. Vul voor inschakelen vanuit stand-by eventueel het MAC-adres van de actieve tv-netwerkverbinding in. Activeer inschakelen via het netwerk op de tv indien ondersteund. Wake-on-LAN is afhankelijk van tv, netwerk en Docker. Bij een spanningsloos toestel werkt het niet.
4. Kies **Televisie koppelen**, geef toestemming op het scherm en kies **Verbinding testen**. De toegangscode blijft lokaal in data/television.json. De app controleert het apparaat-ID opnieuw. De verbinding gebruikt de lokale Samsung-interface met een zelfondertekend certificaat. Gebruik alleen een vertrouwd thuisnetwerk.
5. Met automatisch synchroniseren aan controleert de app tijdens stilstand ongeveer elke 20 seconden de status en in Art Mode ongeveer elke minuut de reeks. Bij een gewijzigde reeks probeert de app direct te synchroniseren. **Nu synchroniseren** werkt ook als automatisch synchroniseren uitstaat. Bij een onbekende status, stand-by of gewoon tv-kijken wacht de automatische overdracht op bevestigde Art Mode.
6. Alleen **Nu tonen op tv** kan een weksignaal sturen en het kijken onderbreken. De app synchroniseert en selecteert de eerste collage. Pas in Art Mode de wisseltijd toe om de diashow van Mijn foto's te starten. De collages staan standaard in willekeurige volgorde. Dat kun je bij de tv-instellingen uitzetten. Ondersteuning verschilt per model. De diashow kan ook handmatig toegevoegde foto's tonen. **Huidige collage bekijken** toont alleen een herkenbare collage van de actuele reeks.

Bewaar de registers data/tv-art-*.json. De app verwijdert oude eigen uploads pas na controle van de nieuwe reeks, de apparaatidentiteit, het toegewezen foto-ID en de miniatuur. Zonder controle blijven oude beelden op de tv staan. Foto's van andere toepassingen en eerder via Home Assistant geüploade foto's worden niet overgenomen. Ontkoppelen verwijdert de lokale koppeling, geen foto's. Trek de toestemming op de tv apart in.

## 3. Variatie en privacy

De standaard is 16 collages per etmaal met 2–6 foto's. Kies tot 60 collages en 1–168 uur. De app zet de volgende reeks één voor één klaar en is daarmee halverwege de looptijd klaar. Reken daarom op schijfruimte voor twee reeksen. Een wijziging in de bron start bij de volgende controle (15 minuten) een nieuwe reeks. Die verschijnt zodra alle collages klaar zijn. Nieuw toegevoegde foto's gaan altijd voor, ook buiten het seizoen en binnen het deel van hun album. Kies één maximum. Bij 5 wisselt de app tussen 2 en 5 foto’s, bij 2 tussen 1 en 2. Kies 1 voor losse foto’s. Van oudere instellingen telt de hoogste keuze. De laatste dia kan kleiner zijn. Met de seizoensvoorkeur uit is per ronde ieder uniek bestand één keer aan de beurt. Bij de overgang kan een collage worden aangevuld uit de volgende ronde. Als de map kleiner is dan de gekozen groepsgrootte past de app die aan. Het geheugen meet gegenereerde beelden, geen werkelijke kijktijd. Bewaar data bij updates. Dezelfde opname in twee verschillende bestandsformaten kan dubbel voorkomen.

De app probeert foto's van verschillende datums te combineren als een datum bekend is en beperkt uitsnijden met passende vakken. Onder **Lay-out** kies je een van zeven stijlen, of **Afwisselend** voor een andere stijl per collage. Plakboek en Zwevend tonen volledige foto's. Mozaïek, Vormen, Diagonaal en Blikvanger snijden foto's uit. Bij Raster blijven bij grote afwijkingen randen vrij en kun je ‘zonder bijsnijden’ kiezen. Klik na een andere keuze op **Opslaan en reeks maken**. Geen gezichtsherkenning. Uitvoer is 3840 × 2160 JPEG.

Seizoen verandert de basiskleur per kwartaal vanaf december, maart, juni en september.

## Problemen oplossen

| Probleem | Controle |
| --- | --- |
| Tv zoeken levert niets op | Zet de tv aan en vul het lokale IPv4-adres handmatig in. SSDP bereikt de container niet op elk netwerk. |
| Status blijft onbekend | Controleer de toestemming op de tv en gebruik **Verbinding testen**. Zonder bevestigde Art Mode stuurt de automatische synchronisatie geen foto's. |
| De vorige reeks blijft staan | Controleer de bron, vrije ruimte en het totaalbudget. Probeer de openbare albumlink in een privévenster zonder Apple-login. |
| De tv toont ook andere foto’s | De Samsung-diashow gebruikt de collectie Mijn foto's. De app laat handmatig toegevoegde foto's en niet-geverifieerde uploads staan. |

## Controle

De gezondheidscontrole test de lokale webserver en achtergrondtaak. Controleer ook een JPEG in output. Bij een herstartlus controleer je eerst het wachtwoord, daarna de toegangsrechten van PUID en PGID. Bij een poortconflict wijzig je alleen 8787 in compose.yaml. Zie [testplan](TESTING.md).

Lees gallery.py (selectie en beelden), server.py (planning en webverzoeken), index.html (beheer), icloud.py, frame_tv.py, storage.py en Dockerfile. Test met python3 -B test_gallery.py in een omgeving met Pillow. De Docker-build downloadt twee vastgezette Python-pakketten en de Python-basisimage. Dit is geen onafhankelijke beveiligingsaudit. Voer tests uit voordat je de tv koppelt. Apparaten en lokale netwerkconfiguratie kunnen afwijken.

## English

### Runtime networking

The Linux container starts the web app with a seccomp filter before loading the image codecs. The small standard-library process in local_net.py handles private LAN connections and checks iCloud HTTPS endpoints. Public album metadata, image downloads and their DNS lookups require internet. There is no remote TV service or weather provider. Docker may download the base image and image codecs during the build. Process restrictions do not replace a NAS firewall. The TV control certificate is pinned on first pairing.

### NAS installation

1. Use Docker with Compose v2 or newer. Extract the develop ZIP to a dedicated folder such as `/volume1/docker/Frame-TV-Moments`. Keep the Mac test directory off the NAS. Create empty `data` and `output` folders and a `photos` folder. Leave photos empty for iCloud. A local NAS folder remains available as an alternative.
2. Copy `.env.example` to `.env` next to `compose.yaml`. Set NAS_IP to the NAS LAN IPv4 address. Use a unique random password of at least 20 letters and digits. Set PUID and PGID to the numeric user and group IDs from `id`. Grant that account read access to photos and read/write access to output and data.
3. In UGREEN Docker Projects use the extracted directory, Dockerfile, .env and compose.yaml. Alternatively use SSH in that directory.

```bash
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
docker compose logs --tail 50
```

4. Open `http://NAS-IP:8787`, sign in with your password and choose NL or EN. Plain HTTP does not encrypt credentials or photos. Use a private trusted network, preferably behind an HTTPS reverse proxy. Do not forward the port to the internet. Keep .env, data and photos private.
5. Paste the public shared album link, or choose the local NAS folder and place images in `photos`. Saving regenerates the slides immediately. Check a 3840 × 2160 JPEG in output before connecting the TV. The preview shows generated slides. Check the TV status on the slideshow page. Pair under **Settings → TV**. Health checks verify the local server and worker. If startup fails, check credentials, directory permissions and port 8787.

### Sign in and add to your phone

You stay signed in for 90 days, renewed on every visit. **Sign out** below the slideshow applies to that device only. Change `FRAME_PASSWORD` and recreate the container to sign out every device. Five wrong attempts pause sign-in for a minute.

On iPhone use Safari → Share → **Add to Home Screen** and keep **Open as Web App** on. This works over `http://NAS-IP:8787`. On Android use Chrome → menu → **Add to Home screen**. Over HTTP this is usually a shortcut that opens in Chrome. Installing it as an app requires HTTPS. The phone must be able to reach the NAS. No photos are stored for offline use.

For HTTPS add the `tailscale` service from `compose.https.yaml` and keep the `tailscale` folder next to `compose.yaml`. Enable MagicDNS and HTTPS Certificates in the [Tailscale DNS settings](https://login.tailscale.com/admin/dns). Follow the sign-in link in the container log and disable key expiry for `frame-tv` under [Machines](https://login.tailscale.com/admin/machines). Open `https://frame-tv.YOUR-TAILNET.ts.net` in Chrome on a phone running Tailscale, sign in and choose **Install app** in the footer or menu. The address works only inside your tailnet, but its name appears in public certificate logs. Keep `tailscale/state` private and preserve it during updates. Any other HTTPS proxy works if it has a valid certificate and sends `X-Forwarded-Proto: https`.

### Storage

Storage reports data and output files. The app checks a 2,000 MB total budget, a 1,000 MB main cache, a 500 MB guest cache and 2,000 MB free space by default. Allow room for staging the next set. This is an application budget, not a filesystem quota. Automatic cleanup expires copies unused for seven days and evicts least recently used downloads when space is needed. Guest cleanup runs independently on successful resume or guest album change. Clean up now applies saved limits. Clear all downloads removes verified downloads, keeping current slides. Old unverified downloads count toward the budget and are preserved. Keep photos, data and output separate. Source photos are outside the budget.

### Immediate controls

Sync now checks the saved source immediately. Guest mode keeps 1–60 selected photos as individual slides or variable-size collages until you resume normal generation.

The source check runs roughly every 15 minutes. The generation interval controls when to make a new set, while the slide interval controls playback on the TV. Apply it in Art Mode. Manual sync can transfer the current set in Art Mode even with automatic sync disabled.

### Shared guest album

Choose Guest photos → Shared album and paste the public iCloud or Google Photos album URL. Show album uses up to 60 unique photos, newest known dates first. Sync now refreshes immediately. Successful resume removes the guest key and clears managed guest downloads by default. Disable public sharing separately at Apple or Google. Anyone with the link can view the album.

### Pair Samsung The Frame directly

Disable previous folder sync before using direct sync. Power on the TV and choose **Pair TV**. Discover the TV via SSDP or enter its private IPv4 address. Accept the pairing prompt on the TV. Keep TCP 8001, 8002 and negotiated transfer ports on the trusted LAN. The app expects the TV to report its power state and support secure Samsung Art Mode on port 8002. Pairing data stays in data/television.json. Save the per-TV upload registries with the rest of data. No Home Assistant is needed.

Sync only transfers files in confirmed Art Mode. Only **Show on TV now** may send Wake-on-LAN, enter Art Mode and select the first slide. Wake requires a matching MAC address, TV support and network delivery. Apply the interval while in Art Mode. Collages appear in random order by default; turn this off in the TV settings. The native My Photos rotation can include other photos. The TV offers nothing below 3 minutes, so the app changes the slides itself at 30 seconds and 1 minute. With **Change one or two photos at a time** the app does this at every interval to keep the order. Keep the NAS running for this. Slides pause while a new set is made or transferred. Unverified old images are retained. Unpairing leaves photos on the TV.

### Public iCloud album

Enable the public website for a dedicated shared album. Anyone with the URL can view it. Check the URL in a private window. Use a public photos.icloud.com/shared/album/… or www.icloud.com/sharedalbum/#… link, not an invitation. Choose Shared albums → Add album, enter a name and paste the link. Tick one or more albums and save. With more than one album, the sliders set how much of the slideshow comes from each; 0% leaves an album out. A photo appears at most once per slideshow, so a small album may not reach its share. The others then fill in. Use Manage albums to rename or remove them. No Apple ID is required. Internet access is needed. The unofficial Apple interfaces may change. Test with non-sensitive images first.

The first import may take time. The app polls every 15 minutes. An empty or unreachable album preserves previous slides. Storage settings control cache retention. If one of the chosen albums is briefly unreachable, the previous slides stay until the next set is due. The links are kept in `data/albums.json`; a link from an earlier version (`data/album.key`) is adopted automatically. Remove an album under Manage albums to disconnect it. Disable public sharing separately at Apple. To remove copies, stop the container and inspect `data/icloud`, previews, output and the TV.

### Shared Google Photos album (Android)

Open the album in Google Photos, choose Share and create or copy the link. In the app choose Add album → Android (Google Photos) and paste the photos.app.goo.gl/… or photos.google.com/share/…?key=… link. No Google account is needed, but link sharing must be on. Anyone with the link can view the album. Mixing, seasons and guest mode work as with iCloud. Videos are skipped. The NAS only contacts photos.app.goo.gl, photos.google.com and lh3.googleusercontent.com for this. Google offers no official interface, so a change at Google may require an app update.

### Selection and privacy

Defaults are 16 slides every 24 hours, with 2–6 photos per collage. Choose a maximum of 5 for 2–5 photos, 2 for 1–2, or 1 for single photos. The highest previously selected number becomes the maximum. Set 1–60 slides and 1–168 hours. The next set is prepared one collage at a time and is ready halfway through the current one, so allow disk space for two sets. Source changes are noticed every 15 minutes and start a new set, which appears once all collages are ready. Newly added photos always come first, also outside the season and within the share of their album. Seasonal selection prefers the current northern meteorological season across years, starting in December, March, June and September. Dates come from EXIF or filenames for local photos and from album metadata for iCloud. The app favours unused or least recently selected photos, mixes dates where possible and fills gaps from nearby months, undated images and other seasons. The final slide can be smaller. Disable this option to rotate through all images. The end of a cycle may be filled from the next cycle. History tracks generation, not screen time. Different encodings may duplicate a photo. Full-image mode avoids cropping. No face recognition is used.

Seasonal colours are independent.

### Troubleshooting

If discovery fails, enter the TV’s private IPv4 address and test the connection. When the status is unknown, check the TV permission prompt. Automatic transfer waits for confirmed Art Mode. If the previous slides remain, check the source, available space and storage budget. Verify the public album link in a private browser window without signing in.

### Updates and rollback

Stop the service and make a verified backup of the entire project. Replace only source files. Keep .env, photos, data, output, existing mounts. Rebuild with the commands above. If necessary stop the new service, restore the previous source and matching saved data, then rebuild. See [testing](TESTING.md#english).

### Prebuilt image

GitHub builds and tests an Intel and ARM image for every change on `main`: `ghcr.io/dylan2531/frame-tv-moments:latest`. Use `compose.image.yaml` instead of `compose.yaml` so the NAS builds nothing. Redeploy the project to pull the newest image. To roll back, replace `latest` with the full commit ID of an earlier version. A private image requires a one-time sign-in to ghcr.io with a GitHub token that has `read:packages`.
