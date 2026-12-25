# Frame TV Moments • zelf hosten op UGREEN

Maak eerst een test met 8–12 foto's, waarvan enkele staand. Je kunt de webpagina en de uitvoer bekijken voordat je Home Assistant koppelt. De TV blijft je eigen wisseltijd gebruiken.

## Nieuw in 1.1

Behoud bij een update de bestaande projectmap, volumes en Home Assistant-paden. De voorbeeldpaden hieronder gelden voor nieuwe installaties. Stop de container, vervang alleen de bronbestanden en bouw opnieuw met docker compose up -d --build. Bewaar je eigen .env, photos, data en output. Er is geen externe hosting nodig.

### Rechtstreeks vanaf een openbaar iCloud-album
Maak in Apple Foto’s een apart gedeeld album, bijvoorbeeld Frame TV. Schakel in de albumdetails de openbare website in of kies de openbare weblink die zonder Apple-login in een privévenster te bekijken is. Een privé-uitnodiging of tijdelijke link naar losse foto's is hiervoor ongeschikt. Iedereen met de openbare link kan meekijken. Plak de link uitsluitend in de eigen beveiligde beheeromgeving. Gebruik bij voorkeur HTTPS via je eigen reverse proxy, want de ingebouwde HTTP-server versleutelt het verkeer niet.

Kies Fotobron → Openbaar iCloud-album, plak de link en klik op Opslaan en reeks maken. Laat het veld bij volgende wijzigingen leeg om de huidige link te behouden. Ondersteunde vormen zijn photos.icloud.com/shared/album/… en www.icloud.com/sharedalbum/#… . De NAS heeft internet nodig, geen Mac of Apple-wachtwoord. De eerste download kan lang duren. Elke 15 minuten wordt opnieuw gekeken. De Apple-koppeling gebruikt ongedocumenteerde interfaces. Live werking is nog te testen. Een leeg of onbereikbaar album behoudt de laatste reeks, ook na intrekken van een link. Bij een geslaagde volledige download worden vervallen bestanden uit de cache van dat album verwijderd.

De geheime linkcode staat lokaal in data/album.key. Kies NAS en vink het wissen van de link aan om de verbinding te stoppen. De cache in data/icloud blijft dan bestaan. Wis desgewenst met gestopte container die cache en controleer ook de uitvoer, previews en tv. Schakel de openbare website apart bij Apple uit. Deel de map data nooit. Gebruik voor openbare broncode alleen de bestanden uit de schone distributie. Kies voor publicatie zelf een passende licentie.

### Slimme fotoselectie
Foto’s uit dit seizoen eerst staat standaard aan en werkt los van achtergrondkleur en weer. Winter is december t/m februari, lente maart t/m mei, zomer juni t/m augustus, herfst september t/m november. Het systeem gebruikt de originele EXIF-datum, een datum in de bestandsnaam (bij iCloud de aangeleverde opnamedatum) of de EXIF-wijzigingsdatum. Datumloze foto's kunnen aanvullen. Het systeem herkent geen sneeuw of strand en gaat uit van Nederlandse seizoenen.

Binnen een reeks krijgt iedere foto maximaal één plek. Eerst komen passende maanden uit alle jaren, met voorrang voor ongebruikte en daarna het langst geleden gekozen beelden. Foto’s van verschillende dagen krijgen waar mogelijk een eigen plaats in de collage. Daarna volgen reservemateriaal uit nabije maanden, datumloze beelden en andere seizoenen. Bij te weinig materiaal kan de laatste collage kleiner zijn. Een kleine wintercollectie kan dagelijks terugkomen. Bij voldoende winterbeelden blijven andere seizoenen buiten de selectie. Schakel de voorkeur uit voor een volledige rotatie van alle foto's.

## 1. NAS

1. Pak de projectmap uit, bijvoorbeeld in /volume1/docker/Frame-TV-Moments. Gebruik nieuwe, lege mappen data en output. Zet foto's in photos, eventueel per album in een submap. De app leest alle onderliggende mappen. Identieke bestanden tellen maar één keer. Gebruik alleen vertrouwde foto's.
2. Kopieer .env.example naar .env naast compose.yaml. Op macOS toont Cmd+Shift+punt verborgen bestanden. Vul het lokale IPv4-adres van de NAS in, niet dat van de tv. Kies een uniek willekeurig wachtwoord van 20 of meer letters en cijfers. PUID en PGID zijn de numerieke gebruiker en groep voor dit project (via SSH met id te achterhalen). Geef deze account leesrechten op photos en lees- en schrijfrechten op data en output. Laat de Home Assistant-gebruiker output lezen.
3. Open Docker → Project op de NAS. Kies de uitgepakte map als projectpad en gebruik de bestaande compose.yaml inclusief .env en Dockerfile. Als de interface geen lokale builds ondersteunt, gebruik dan via SSH in die map:
   
       docker compose config --quiet
       docker compose up -d --build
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

Lees gallery.py (selectie en beelden), server.py (planning en webverzoeken), index.html (beheer), Mac/Album.swift en Dockerfile. Test met python3 -B test_gallery.py in een omgeving met Pillow. De Docker-build downloadt twee vastgezette Python-pakketten en de Python-basisimage. Dit is geen onafhankelijke beveiligingsaudit. Voer tests uit voordat je de tv koppelt. Apparaten en lokale netwerkconfiguratie kunnen afwijken.
