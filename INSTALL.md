# Installatie / Installation

[Nederlands](#nederlands) · [English](#english) · [README](README.md)

## Nederlands

Maak eerst een test met 8–12 foto's, waarvan enkele staand. Je kunt de webpagina en de uitvoer bekijken voordat je Home Assistant koppelt. De TV blijft je eigen wisseltijd gebruiken.

### Bijwerken en terugzetten

Maak voor een update een reservekopie van de volledige installatie. Controleer of de kopie leesbaar is. Bij problemen stop je de nieuwe versie, herstel je de vorige versie met de bijbehorende instellingen en uitvoer en bouw je opnieuw.

Behoud bij een update de bestaande projectmap, volumes en Home Assistant-paden. De voorbeeldpaden hieronder gelden voor nieuwe installaties. Stop de container, vervang alleen de bronbestanden en bouw opnieuw met docker compose up -d --build. Bewaar je eigen .env, photos, data en output. Er is geen externe hosting nodig.

### Rechtstreeks vanaf een openbaar iCloud-album
Maak in Apple Foto’s een apart gedeeld album, bijvoorbeeld Frame TV. Schakel in de albumdetails de openbare website in of kies de openbare weblink die zonder Apple-login in een privévenster te bekijken is. Een privé-uitnodiging of tijdelijke link naar losse foto's is hiervoor ongeschikt. Iedereen met de openbare link kan meekijken. Plak de link uitsluitend in de eigen beveiligde beheeromgeving. Gebruik bij voorkeur HTTPS via je eigen reverse proxy, want de ingebouwde HTTP-server versleutelt het verkeer niet.

Kies Fotobron → Openbaar iCloud-album, plak de link en klik op Opslaan en reeks maken. Laat het veld bij volgende wijzigingen leeg om de huidige link te behouden. Ondersteunde vormen zijn photos.icloud.com/shared/album/… en www.icloud.com/sharedalbum/#… . De NAS heeft internet nodig, geen Mac of Apple-wachtwoord. De eerste download kan lang duren. Elke 15 minuten wordt opnieuw gekeken. De Apple-koppeling gebruikt ongedocumenteerde interfaces. Live werking is nog te testen. Een leeg of onbereikbaar album behoudt de laatste reeks, ook na intrekken van een link. Bij een geslaagde volledige download worden vervallen bestanden uit de cache van dat album verwijderd.

De geheime linkcode staat lokaal in data/album.key. Kies NAS en vink het wissen van de link aan om de verbinding te stoppen. De cache in data/icloud blijft dan bestaan. Wis desgewenst met gestopte container die cache en controleer ook de uitvoer, previews en tv. Schakel de openbare website apart bij Apple uit. Deel de map data nooit. Gebruik voor openbare broncode alleen de bestanden uit de schone distributie. Kies voor publicatie zelf een passende licentie.

### Slimme fotoselectie
Foto’s uit dit seizoen eerst staat standaard aan en werkt los van achtergrondkleur en weer. Winter is december t/m februari, lente maart t/m mei, zomer juni t/m augustus, herfst september t/m november. Het systeem gebruikt de originele EXIF-datum, een datum in de bestandsnaam (bij iCloud de aangeleverde opnamedatum) of de EXIF-wijzigingsdatum. Datumloze foto's kunnen aanvullen. Het systeem herkent geen sneeuw of strand en gaat uit van Nederlandse seizoenen.

Met de seizoensvoorkeur aan krijgt iedere foto maximaal één plek per reeks. Eerst komen passende maanden uit alle jaren, met voorrang voor ongebruikte en daarna het langst geleden gekozen beelden. Foto’s van verschillende dagen krijgen waar mogelijk een eigen plaats in de collage. Daarna volgen reservemateriaal uit nabije maanden, datumloze beelden en andere seizoenen. Bij te weinig materiaal kan de laatste collage kleiner zijn. Een kleine wintercollectie kan dagelijks terugkomen. Bij voldoende winterbeelden blijven andere seizoenen buiten de selectie. Schakel de voorkeur uit voor een volledige rotatie van alle foto's.

## 1. NAS

Gebruik Docker met Compose v2 of nieuwer. Bouw vanuit de uitgepakte develop-map. Gebruik voor productie uitsluitend `compose.yaml`. Maak vooraf `photos`, `output` en `data` aan. Via SSH kan dat met `mkdir -p photos output data`. Gebruik eigen mappen en geef uitsluitend de benodigde rechten. Kopieer `.test` niet mee naar de NAS.

1. Pak de projectmap uit, bijvoorbeeld in /volume1/docker/Frame-TV-Moments. Gebruik nieuwe, lege mappen data en output. Zet foto's in photos, eventueel per album in een submap. De app leest alle onderliggende mappen. Identieke bestanden tellen maar één keer. Gebruik alleen vertrouwde foto's.
2. Kopieer .env.example naar .env naast compose.yaml. Op macOS toont Cmd+Shift+punt verborgen bestanden. Vul het lokale IPv4-adres van de NAS in, niet dat van de tv. Kies een uniek willekeurig wachtwoord van 20 of meer letters en cijfers. PUID en PGID zijn de numerieke gebruiker en groep voor dit project (via SSH met id te achterhalen). Geef deze account leesrechten op photos en lees- en schrijfrechten op data en output. Laat de Home Assistant-gebruiker output lezen.
3. Open Docker → Project op de NAS. Kies de uitgepakte map als projectpad en gebruik de bestaande compose.yaml inclusief .env en Dockerfile. Als de interface geen lokale builds ondersteunt, gebruik dan via SSH in die map:
   
       docker compose config --quiet
       docker compose up -d --build --wait
       docker compose ps
       docker compose logs --tail 50

4. Open http://IP-VAN-DE-NAS:8787 en log in als frame met je eigen wachtwoord. De ingebouwde webserver gebruikt HTTP Basic zonder versleuteling. Gebruik alleen op een afgeschermd, vertrouwd netwerk, liefst achter een HTTPS-proxy. Zet geen poort open naar internet. Bescherm .env en de mappen met privéfoto's. De app heeft geen toegang tot Docker, Apple-inloggegevens of een Home Assistant-token nodig.
5. Kies album, aantallen en stijl. Opslaan maakt direct een reeks en vervangt de eerdere gegenereerde bestanden. Bekijk ook output op de NAS. Er is geen aparte publicatiestap. De voorvertoning toont de bestanden, geen live tv-status.

## 2. The Frame Keuken in Home Assistant Container

Maak eerst een kopie van je huidige Home Assistant Compose-configuratie. Voeg aan de bestaande volumes van de Home Assistant-service één regel toe, met het werkelijke NAS-pad:

    - /volume1/docker/Frame-TV-Moments/output:/media/frame-tv-moments:ro

Behoud alle bestaande volumes, met name /config. Laat Docker het Home Assistant-project met die wijziging opnieuw aanmaken. In Home Assistant ga je naar Instellingen → Apparaten en diensten → SamsungTV Smart and Art Mode → configureren bij The Frame Keuken → geavanceerde opties → Folder Sync. Gebruik:

- Folder = /media/frame-tv-moments
- What to delete = synced. Gebruik nooit all voor deze opzet, want daarmee kun je privéfoto’s op de tv kwijtraken.
- Matte = none. De rand zit al in de collage.
- Slideshow = 3min en Shuffle aan, of keep voor je werkende instelling.
- Controle elke 5 minuten. Laat de tv in Art Mode. Controleer in Mijn foto's of de collages zijn toegevoegd. Bij problemen kun je in Hulpmiddelen → Acties samsungtv_smart.art_folder_sync uitvoeren op de mediaspeler van de tv en de reactie bekijken. Dit kan de tv wekken.

Samsung wisselt door heel Mijn foto's. Eerder handmatig toegevoegde foto's kunnen tussen de collages verschijnen. Er wordt geen foto uit dat album verwijderd door de generator zelf. Schakel Folder Sync eerst uit voordat je de installatie weghaalt. Controleer bij problemen de versie van de community-integratie op https://github.com/TheFab21/ha-samsungtv-smart.

## 3. Optioneel gedeeld iCloud-album via de Mac

In plaats van een publieke albumlink gebruikt de meegeleverde hulp de lokale Foto's-bibliotheek via Apple PhotoKit. De Mac moet ingelogd, wakker en met de NAS verbonden zijn voor nieuwe imports. De tv kan bestaande collages onafhankelijk blijven tonen.

1. Zet Gedeelde albums aan in Foto's op de Mac. Controleer of het gekozen album met een unieke naam zichtbaar is. Koppel de NAS in Finder via Cmd+K en smb://IP-VAN-DE-NAS en maak een submap in photos, bijvoorbeeld Gezin.
2. Kopieer de map Mac naar een lokale map op je Mac. Open daar Terminal en voer bash build.command uit. Vereist de Apple Command Line Tools (xcode-select --install). De app wordt lokaal gebouwd en ondertekend, zonder vooraf gecompileerde code in dit pakket.
3. Open FrameAlbum.app, geef toegang tot Foto's en kies de exacte albumnaam en doelmap. PhotoKit vraagt volledige bibliotheektoegang. De code leest alleen beelden uit het gekozen album. Gebruik de menubalkknop Frame om te wisselen of bij te werken. Houd de aanwijzer erboven voor de laatste melding. Voeg de app eventueel toe aan Inloggen-onderdelen.
4. De hulp controleert om de 15 minuten. Hij voegt nieuwe foto's als JPEG toe, zonder video's, en geeft geen verwijderingen of bewerkingen door. Verwijder ongewenste beelden uit het album én daarna uit de NAS-map. Oude collages kunnen nog op de tv staan tot de volgende succesvolle synchronisatie. Bij een lege bron blijven de vorige collages bewust staan. Controleer dan ook de tv handmatig. Een openbare iCloud-URL wordt niet gebruikt.

## 4. Variatie en privacy

De standaard is 16 collages per etmaal met 2–6 foto's. Kies tot 60 collages en 1–168 uur. Een wijziging in de bron maakt bij de volgende controle (15 minuten) een nieuwe reeks. Het aantal per collage wisselt waar mogelijk. Met de seizoensvoorkeur uit is per ronde ieder uniek bestand één keer aan de beurt. Bij de overgang kan een collage worden aangevuld uit de volgende ronde. Als de map kleiner is dan de gekozen groepsgrootte past de app die aan. Het geheugen meet gegenereerde beelden, geen werkelijke kijktijd. Bewaar data bij updates. Dezelfde opname in twee verschillende bestandsformaten kan dubbel voorkomen.

De app probeert foto's van verschillende datums te combineren als een datum bekend is en beperkt uitsnijden met passende vakken. Bij grote afwijkingen blijven randen vrij. Kies ‘zonder bijsnijden’ voor volledige beelden. Geen gezichtsherkenning. Uitvoer is 3840 × 2160 JPEG.

Seizoen verandert de basiskleur per kwartaal vanaf december, maart, juni en september. Weer is standaard uit. Als je het aanzet gaat er bij het maken van de reeks een verzoek naar Open-Meteo met globale coördinaten van Hellevoetsluis. Geen foto's of albumnamen. Zon geeft linnen, neerslag mistblauw, sneeuw wit en onweer antraciet. Bij bewolking of een storing blijft de basiskleur. Bron https://open-meteo.com/ (CC BY 4.0). De wisseltijd per dia stel je apart in op de tv of in Home Assistant.

## Controle

De gezondheidscontrole test de lokale webserver en achtergrondtaak. Controleer ook een JPEG in output. Bij een herstartlus controleer je eerst het wachtwoord, daarna de toegangsrechten van PUID en PGID. Bij een poortconflict wijzig je alleen 8787 in compose.yaml. Zie [testplan](TESTING.md).

Lees gallery.py (selectie en beelden), server.py (planning en webverzoeken), index.html (beheer), Mac/Album.swift en Dockerfile. Test met python3 -B test_gallery.py in een omgeving met Pillow. De Docker-build downloadt twee vastgezette Python-pakketten en de Python-basisimage. Dit is geen onafhankelijke beveiligingsaudit. Voer tests uit voordat je de tv koppelt. Apparaten en lokale netwerkconfiguratie kunnen afwijken.

## English

### NAS installation

1. Use Docker with Compose v2 or newer. Extract the develop ZIP to a dedicated folder such as `/volume1/docker/Frame-TV-Moments`. Keep the Mac test directory off the NAS. Create empty `data` and `output` folders and a `photos` folder. Add 8–12 trusted landscape and portrait photos. Nested albums are supported. Identical files count once.
2. Copy `.env.example` to `.env` next to `compose.yaml`. Set NAS_IP to the NAS LAN IPv4 address. Use a unique random password of at least 20 letters and digits. Set PUID and PGID to the numeric user and group IDs from `id`. Grant that account read access to photos and read/write access to output and data. Grant Home Assistant read access to output only.
3. In UGREEN Docker Projects use the extracted directory, Dockerfile, .env and compose.yaml. Alternatively use SSH in that directory.

```bash
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
docker compose logs --tail 50
```

4. Open `http://NAS-IP:8787`, sign in as **frame** and choose NL or EN. HTTP Basic does not encrypt credentials or photos. Use a private trusted network, preferably behind an HTTPS reverse proxy. Do not forward the port to the internet. Keep .env, data and photos private.
5. Saving regenerates the slides immediately. Check a 3840 × 2160 JPEG in output before connecting the TV. The preview shows generated files, not TV status. Health checks verify the local server and worker. If startup fails, check credentials, directory permissions and port 8787.

### Home Assistant Container

Back up your Home Assistant configuration. Add this read-only mount under the existing service volumes, keeping /config and all other mounts. Adjust the NAS path as needed and recreate the Home Assistant container.

```yaml
- /volume1/docker/Frame-TV-Moments/output:/media/frame-tv-moments:ro
```

In Settings → Devices & services → [SamsungTV Smart and Art Mode](https://github.com/TheFab21/ha-samsungtv-smart), configure your TV under advanced options → Folder Sync. Set Folder to `/media/frame-tv-moments`, deletion to **synced** and Matte to **none**. Never select **all** as this can remove personal photos. Keep your existing slideshow interval or choose 3 minutes with shuffle. Check every 5 minutes. Leave the TV in Art Mode and check My Photos. Manual photos may appear too. The action `samsungtv_smart.art_folder_sync` may wake the TV. Options vary by integration version. Disable sync before removing the installation.

### Public iCloud album

Enable the public website for a dedicated shared album. Anyone with the URL can view it. Check the URL in a private window. Use a public photos.icloud.com/shared/album/… or www.icloud.com/sharedalbum/#… link, not an invitation. Choose Public iCloud album, paste the link and save. Leave it blank on subsequent saves to keep the link. No Apple ID is required. Internet access is needed. The unofficial Apple interfaces may change. Test with non-sensitive images first.

The first import may take time. The app polls every 15 minutes. An empty or unreachable album preserves previous slides. Successful complete downloads remove stale cached files for that album. The secret is in `data/album.key`. Select NAS and forget the saved link to disconnect. Disable public sharing separately at Apple. To remove copies, stop the container and inspect `data/icloud`, previews, output and the TV.

### Optional private Mac import

Enable Shared Albums in Photos. Use a unique album name. Connect the NAS via Finder with Cmd+K and `smb://NAS-IP`. Create a subfolder under photos. In the Mac folder run `bash build.command` with Apple Command Line Tools installed (`xcode-select --install`). Open FrameAlbum.app, grant full Photos access and select the album and destination. The helper uses PhotoKit and the system language. Use the Frame menu to update or change the album. Hover for status and optionally add to Login Items.

The Mac must be awake, signed in and connected. Every 15 minutes new photos are copied as JPEGs. Videos, edits and deletions are not propagated. Remove unwanted images from the source and NAS separately. Old slides may remain on the TV until a successful sync. No public link is needed.

### Selection and privacy

Defaults are 16 slides every 24 hours, with 2–6 photos per collage. Set 1–60 slides and 1–168 hours. Source changes can trigger a new set every 15 minutes. Seasonal selection prefers the current northern meteorological season across years, starting in December, March, June and September. Capture dates come from EXIF, filenames or EXIF modification dates. The app favours unused or least recently selected photos, mixes dates where possible and fills gaps from nearby months, undated images and other seasons. The final slide can be smaller. Disable this option to rotate through all images. The end of a cycle may be filled from the next cycle. History tracks generation, not screen time. Different encodings may duplicate a photo. Full-image mode avoids cropping. No face recognition is used.

Seasonal colours are independent. Optional weather sends approximate Hellevoetsluis coordinates to [Open-Meteo](https://open-meteo.com/) (CC BY 4.0), without photos or album names. Sun, precipitation, snow and thunderstorms can change the background. An outage preserves the base colour.

### Updates and rollback

Stop the service and make a verified backup of the entire project. Replace only source files. Keep .env, photos, data, output, existing mounts and Home Assistant paths. Rebuild with the commands above. If necessary stop the new service, restore the previous source and matching saved data, then rebuild. See [testing](TESTING.md#english).
