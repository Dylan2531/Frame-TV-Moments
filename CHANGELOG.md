# Wijzigingen / Changes

## 1.2 · develop

### Klaar om te delen / Ready to share

- De code heeft een MIT-licentie. De installatiehandleiding raadt aan om zelf te bouwen, want dat werkt voor iedereen. / The code has an MIT License. The installation guide recommends building it yourself, because that works for everyone.
- Komt een albumfoto niet binnen, dan slaat de app die over en maakt hij de reeks af. Pas na vijf mislukte downloads na elkaar stopt hij. / When an album photo does not arrive, the app skips it and finishes the set. It only stops after five failed downloads in a row.
- Zijn alle beelden van de tv gewist, dan zet de app de reeks er opnieuw op. / When every image was removed from the TV, the app sends the set again.
- Op Frames vanaf 2022 kan de app zijn eigen oude collages nu herkennen en verwijderen. Collages die daar al stonden, verwijder je zelf op de tv. Alleen met een nagebootste tv getest. / On Frames from 2022 the app can now recognise and remove its own old collages. Remove collages that were already there on the TV yourself. Only tested with a simulated TV.
- Kleuren van iPhone-foto's worden omgezet, zodat ze niet flets worden. / Colours of iPhone photos are converted, so they do not turn pale.
- Albumfoto's lopen niet meer vast na een teruggezette back-up. / Album photos no longer get stuck after restoring a backup.

### Duidelijke uitleg en installatie / Clear introduction and installation

- De GitHub-pagina legt uit waar de app voor is en wat hij kan, met voorbeelden van collages en schermen. De [installatiehandleiding](INSTALL.md) gaat stap voor stap van een lege map naar de eerste collage op je tv. Alles over dagelijks gebruik staat apart in [Gebruiken](docs/gebruik.md). Nederlands en Engels hebben elk eigen pagina's. / The GitHub page explains what the app is for and what it can do, with sample collages and screens. The [installation guide](INSTALL.en.md) goes step by step from an empty folder to the first collage on your TV. Everyday use has its own page, [Using the app](docs/usage.md). Dutch and English each have their own pages.

### Eigen pagina voor instellingen / Settings on their own page

- Bovenin wissel je tussen **Fotoreeks** en **Instellingen**. De instellingen zijn verdeeld in Foto's, Collage, Wisselen, Televisie, Opslag en App. Je televisie en opslag openen niet meer in een venster. Uitloggen, installeren en de taal staan bij App. / Switch between **Slideshow** and **Settings** at the top. Settings are divided into Photos, Collage, Rotation, TV, Storage and App. Your TV and storage no longer open in a window. Signing out, installing and the language are under App.
- De opslagknop verschijnt zodra je iets wijzigt. Wijzigingen blijven staan als je tussendoor naar je fotoreeks gaat, en daar zie je dat ze nog niet zijn opgeslagen. Een nieuwe reeks zonder iets te wijzigen maak je bij je fotoreeks. / The save button appears once you change something. Edits stay when you visit your slideshow in between, which tells you they are not saved yet. To make a new slideshow without changing anything, use the button at your slideshow.

### Lay-out eerst bekijken met je eigen foto's / Preview a layout with your own photos

- Kies je een lay-out, dan verschijnt eronder meteen een voorbeeldcollage met foto's uit je opgeslagen fotobron. Je huidige reeks en de tv veranderen pas als je opslaat. Klik door de lay-outs om ze met dezelfde foto's te vergelijken, kies **Andere foto's** voor een nieuwe greep, of klik op het voorbeeld om het groot te zien. Een andere achtergrond, tussenruimte of een ander aantal foto's zie je er ook in terug. / When you choose a layout, a sample collage with photos from your saved source appears right below it. Your current slideshow and the TV only change when you save. Click through the layouts to compare them with the same photos, choose **Other photos** for a new pick, or click the sample to see it large. It also shows changes to the background, spacing and number of photos.

### Gedeelde albums van Android / Shared albums from Android

- Naast iCloud kun je nu ook gedeelde albums van Google Foto's toevoegen, met de openbare link die je op een Android-toestel maakt. Je kunt ze met iCloud-albums mengen en ook voor visite gebruiken. Video's worden overgeslagen. / Besides iCloud you can now add shared Google Photos albums, using the public link you create on an Android device. You can mix them with iCloud albums and use them for guests too. Videos are skipped.
- Google heeft hier geen officiële koppeling voor. Verandert Google de openbare albumpagina, dan kan een aanpassing van de app nodig zijn. / Google offers no official interface for this. If Google changes the public album page, the app may need an update.

### De app blijft bruikbaar tijdens het werk / The app stays usable while it works

- Collages maken en collages naar de tv sturen zijn nu twee aparte achtergrondtaken. Ze kunnen tegelijk lopen en houden de knoppen niet meer tegen. Een opdracht die moet wachten, staat onder de voortgang bij **Hierna**. / Making slides and sending them to the TV are now two separate background tasks. They can run at the same time and no longer lock the controls. A command that has to wait is listed under the progress as **Next**.
- Wijzig je de instellingen terwijl er een reeks wordt gemaakt, dan stopt de app daarmee en begint hij met je nieuwe keuze. De huidige reeks blijft staan tot de nieuwe klaar is. / If you change the settings while a set is being made, the app stops and starts on your new choice. The current set stays until the new one is ready.
- Een lange upload maakt na het lopende beeld plaats voor een tv-opdracht, zoals een andere wisseltijd, en gaat daarna verder waar hij was. / A long upload makes way for a TV command, such as another interval, after the current image and then continues where it was.

### Nieuwe foto's eerst / New photos first

- Voeg je foto's toe aan een gekozen album of map, dan gaan die voor in de eerstvolgende reeks, ook als ze niet van dit seizoen zijn. Passen ze niet allemaal, dan komt de rest in de reeks daarna. Meng je albums, dan houdt elk album zijn deel. Een album dat je voor het eerst kiest, geldt niet in zijn geheel als nieuw. / Photos you add to a chosen album or folder come first in the next set, also when they are not from this season. If they do not all fit, the rest follow in the set after that. When mixing albums, each album keeps its share. An album you choose for the first time does not count as new as a whole.

### Albums mengen met schuifjes / Mix albums with sliders

- Heb je meer dan één gedeeld album, dan geef je elk album met een schuif een deel van de reeks, bijvoorbeeld 60% van een reis en 40% van de kids. Samen is het altijd 100%. Op 0% doet een album niet mee. Bij elk album staat hoeveel foto's er in de huidige reeks zitten. Had je al meer albums aangevinkt, dan krijgen die eerst elk een gelijk deel. / With more than one shared album, a slider gives each album its part of the slideshow, such as 60% of a trip and 40% of the kids. The total is always 100%. At 0% an album is left out. Each album shows how many of its photos are in the current slideshow. Albums you had already ticked start out with equal shares.
- Elke foto komt hooguit één keer in een reeks. Heeft een album te weinig foto's voor zijn deel, dan vullen de andere albums aan. Staat dezelfde foto in twee albums, dan herkent de app dat ook als Apple er twee verschillende bestanden van maakt. Bij foto voor foto wisselen blijft een foto wel een paar collages staan. / Every photo appears at most once in a slideshow. If an album has too few photos for its share, the others fill in. A photo that is in two albums is recognised even if Apple serves two different files. When changing photo by photo, a photo still stays for a few collages.

### Volgende reeks staat ruim van tevoren klaar / The next set is ready well ahead

- De app maakt de volgende reeks voortaan één collage tegelijk, met rust ertussen. Halverwege de looptijd staat alles klaar, dus bij 24 uur ongeveer 12 uur van tevoren. Op het wisselmoment hoeft de NAS alleen nog om te schakelen. Bij **Reeks** zie je hoeveel collages er klaarstaan. Na een herstart gaat de app verder waar die was. / The app now makes the next set one collage at a time, with a rest in between. Everything is ready halfway through the current set, so about 12 hours ahead with a 24 hour set. At the changeover the NAS only has to switch. **Slideshow** shows how many collages are ready. After a restart the app continues where it was.
- Nieuwe of verwijderde foto's in de bron leveren ook een rustig opgebouwde reeks op. De huidige reeks blijft staan tot de nieuwe compleet is, bij 60 collages meestal binnen een uur. Een reeks die je zelf aanvraagt, wordt wel meteen gemaakt. / Added or removed source photos also lead to a calmly built set. The current set stays until the new one is complete, usually within an hour for 60 collages. A set you request yourself is still made right away.

### Zien waarmee de app bezig is / See what the app is doing

- In plaats van **Bezig…** staat er nu welke stap loopt, bijvoorbeeld welk album de app ophaalt, welke collage hij maakt of hoeveel collages al naar de tv zijn. Een percentage en een balk tonen hoe ver die stap is, ook bij de tv. Staat een stap langer dan een minuut stil, dan zegt de app dat. / Instead of **Working…** you now see the current step, such as which album is being fetched, which slide is being made or how many slides have been sent to the TV. A percentage and a bar show how far that step is, also for the TV. If a step stands still for over a minute, the app says so.

### Steeds een andere volgorde / Always a different order

- De collages verschijnen voortaan standaard in willekeurige volgorde, ook als je tv al gekoppeld was. Wisselt de app zelf, dan schudt die na elke ronde opnieuw. Uitzetten kan bij de tv-instellingen. Ook de foto's worden voor elke nieuwe reeks opnieuw geschud, zodat niet steeds dezelfde foto's samen terugkomen. Foto's van het seizoen gaan nog steeds voor als die keuze aanstaat. / Collages now appear in random order by default, also if your TV was already paired. When the app changes the slides, it shuffles again after every round. Turn it off in the TV settings. Photos are reshuffled for every new set too, so the same ones no longer keep returning together. Photos of the season still come first if that option is on.

### Afwisselend zonder herhaling / Mix it up without repeats

- Bij de lay-out **Afwisselend** krijgen twee opeenvolgende nieuwe collages nooit meer dezelfde lay-out. / With **Mix it up**, two consecutive new collages never share a layout.

### Minder collages met twee foto's / Fewer collages of two photos

- Staat het maximum op drie of meer, dan bevat een collage bijna altijd minstens drie foto's. Een collage met twee foto's komt nog maar af en toe voorbij en nooit twee keer achter elkaar, behalve als een klein album niet anders uitkomt. / With a maximum of three or more, a collage nearly always holds at least three photos. A collage of two only appears now and then and never twice in a row, unless a small album leaves no other way.

### Uploaden blijft niet meer hangen / Uploads no longer hang

- Bevestigt de tv een beeld niet, dan stopt het wachten na hooguit 45 seconden per stap, ook als de tv de verbinding openhoudt. De app kijkt of het beeld toch is aangekomen en gaat anders door met het volgende. Het Docker-logboek noemt welk beeld niet lukte. / If the TV does not confirm an image, waiting ends after at most 45 seconds per step, even when the TV keeps the connection open. The app checks whether the image arrived after all and otherwise moves on to the next one. The Docker log names the image that failed.

### Foto voor foto wisselen / Photo by photo

- Per wissel komen er één of twee nieuwe foto's in de collage. De rest blijft op zijn plek. Zijn alle foto's een keer vervangen, dan volgt een nieuwe collage. Zo gaat de app rustiger door je foto's. Uitzetten kan bij **Reeks**. De app bepaalt hierbij de volgorde op de tv, dus laat de NAS aanstaan. / Each change brings one or two new photos into the collage while the rest stays put. Once every photo has been replaced, a new collage follows, so your photos last longer. Turn it off under **Slideshow**. The app controls the order on the TV, so keep the NAS running.

### Meerdere gedeelde albums / Several shared albums

- Bewaar tot 30 gedeelde iCloud-albums met een eigen naam en vink aan welke je wilt tonen. Een foto die in meer gekozen albums staat, telt één keer mee als Apple hem als hetzelfde bestand herkent. Verwijderen vraagt bevestiging met de naam erbij. Je bestaande link blijft werken en heet eerst **Mijn iCloud-album**. / Keep up to 30 named shared iCloud albums and tick the ones to show. A photo in several chosen albums counts once if Apple reports the same file. Removing asks for confirmation and shows the name. Your existing link keeps working and starts out as **Mijn iCloud-album**.

### Kortere wisseltijden / Shorter intervals

- Kies ook 30 seconden of 1 minuut als wisseltijd. De tv kan zelf niet korter dan 3 minuten, dus bij deze tijden wisselt de app de collages. Laat de NAS daarvoor aanstaan. / You can now pick 30 seconds or 1 minute. The TV offers nothing below 3 minutes, so the app changes the slides itself at these intervals. Keep the NAS running.

### Nieuwe lay-outs / New layouts

- Kies onder **Lay-out** uit Plakboek (standaard), Zwevend, Mozaïek, Vormen, Diagonaal, Blikvanger en Raster (de vorige stijl). Met Afwisselend krijgt elke collage een andere lay-out. Bij bijwerken maakt de app een nieuwe reeks in de plakboekstijl.
- Choose Scrapbook (default), Floating, Mosaic, Shapes, Diagonal, Spotlight or Grid (the previous style) under **Layout**. Mix it up gives every slide a different layout. Updating generates a new scrapbook set.

### Kant-en-klare image / Prebuilt image

- GitHub bouwt bij elke wijziging op `main` een image voor de NAS. Met `compose.image.yaml` hoeft de NAS niets meer te bouwen. / GitHub builds an image for the NAS on every change to `main`. With `compose.image.yaml` the NAS no longer builds anything.

### Rustigere bediening / Calmer interface

- De opslagknop blijft in beeld, meldt niet-opgeslagen wijzigingen en laat je ze ongedaan maken. / The save button stays in view, flags unsaved changes and lets you undo them.
- Televisie koppelen staat voorop zolang er geen tv is. Daarna toont hetzelfde blok de status, de bediening en de wisseltijd. / Pairing comes first until a TV is linked. The same card then shows status, controls and interval.
- Instellingen zijn gegroepeerd in Foto's, Collage en Reeks. Achtergronden kies je op kleur. / Settings are grouped into Photos, Collage and Slideshow. Pick backgrounds by colour.
- Fouten, voortgang en een lege reeks hebben elk een eigen uitleg. Een foute visitelink blijft staan zodat je hem kunt verbeteren. / Errors, progress and an empty slideshow are explained separately. An invalid guest link stays in place so you can fix it.
- Foutmeldingen blijven staan tot je iets wijzigt of opnieuw probeert, en zoeken naar foto's meldt het als er niets nieuws is. / Errors stay until you edit or retry, and checking for photos tells you when nothing is new.
- Op de telefoon kun je door het voorbeeld vegen. / Swipe through the preview on your phone.

### Inloggen en telefoon-app / Sign-in and phone app

- Een eigen inlogpagina vervangt het browservenster. Je vult alleen het wachtwoord in en blijft 90 dagen ingelogd. Uitloggen staat onder de fotoreeks. / A sign-in page replaces the browser prompt. Enter only the password and stay signed in for 90 days. Sign out below the slideshow.
- Zet de app op het beginscherm van je telefoon. [Android vereist HTTPS voor een volledige installatie](INSTALL.md#7-op-je-telefoon-zetten). / Add the app to your phone's home screen. Full installation on Android requires HTTPS.
- `compose.https.yaml` geeft de app via Tailscale een HTTPS-adres. Daarna verschijnt **App installeren** onder de fotoreeks. / `compose.https.yaml` gives the app an HTTPS address through Tailscale. **Install app** then appears below the slideshow.
- Scripts die HTTP Basic gebruikten, moeten nu aanmelden via `/login`. / Scripts that used HTTP Basic must now sign in through `/login`.

### Opgelost / Fixed

- JPEG’s met een extra beeld erin (MPO), zoals iPhones die maken, werken nu ook uit iCloud. Een onleesbare foto wordt overgeslagen en stopt niet langer de hele reeks. Het Docker-logboek toont waar een fout optrad. / JPEGs with an embedded extra image (MPO), as written by iPhones, now work from iCloud. An unreadable photo is skipped instead of stopping the whole set. The Docker log shows where an error occurred.
- De app slaat prullenbak- en systeemmappen zoals `#recycle` en `@eaDir` over, ook in submappen. / Recycle bins and system folders such as `#recycle` and `@eaDir` are skipped, including nested ones.
- De Docker-build werkt ook als de NAS uitgepakte bestanden alleen voor de eigenaar leesbaar maakt. / The Docker build also works when the NAS makes extracted files readable by their owner only.
- De knoppen blijven bruikbaar tijdens de periodieke tv-controle. Een opdracht start zodra de controle klaar is. / Controls stay available during the periodic TV check. Commands run as soon as it finishes.

### Zelfstandige NAS-versie

- De NAS maakt en synchroniseert collages zonder Mac-fotohulp of Home Assistant. De eigen Samsung-koppeling ondersteunt één tv, statuscontrole, wisseltijd en Wake-on-LAN via **Nu tonen op tv**.
- De visitestand ondersteunt een handmatige selectie en een apart iCloud-album. Kies losse dia’s of collages met een variabel aantal foto’s.
- Opslagbeheer toont het ruimtegebruik, bewaakt limieten en ruimt gecontroleerde downloads op. De fotomap blijft alleen-lezen.
- De externe weerfunctie is verwijderd. De Linux-container scheidt de beeldverwerking van de netwerktoegang. Alleen de iCloud-functies vereisen internet tijdens gebruik.
- Met `python3 package_nas.py` maak je een NAS-pakket. De offline demo ondersteunt 4K-JPEG-export.

### Standalone NAS version

- The NAS generates and syncs slides without a Mac helper or Home Assistant. The local Samsung client supports one TV, status checks, slide timing and Wake-on-LAN via **Show on TV now**.
- Guest mode accepts selected photos or a separate iCloud album. Choose individual slides or variable-size collages.
- Storage controls report usage, enforce budgets and clean up verified downloads. The source folder stays read-only.
- Removed the external weather feature. The Linux container separates image processing from network access. Only iCloud features require internet at runtime.
- Run `python3 package_nas.py` to build the NAS archive. The offline demo supports 4K JPEG export.

### Webinterface en tests / Web interface and tests

- Afzonderlijke OrbStack-omgeving met 24 testbeelden en opstartcontrole. / Isolated OrbStack environment with 24 sample images and startup checks.
- Opslaan stuurt nu de seizoensvoorkeur mee. / Saving now includes the seasonal preference.
- Nieuwe NAS-installaties starten met rechtstreeks gedeelde iCloud-albums. / New NAS deployments default to direct shared iCloud albums.
- Mobiele instellingen, toetsenbordnavigatie en voortgang bij opslaan. / Mobile settings, keyboard navigation and save progress.
- Installatie- en browsertests bij pushes naar develop. / Installation and browser tests on pushes to develop.
- Wisselen van taal behoudt invoer. De albumkeuze blijft stabiel tijdens automatische controles. / Switching languages preserves drafts. Album controls remain stable while polling.
- De Mac-test gebruikt de lokale gebruikersrechten en wacht op Docker. / The Mac test runs with local user permissions and waits for Docker.
- Na opslaan verschijnt op mobiel direct de voorvertoning. / Mobile returns to the preview after saving.

## 1.1

- Openbare iCloud-albums en selectie per seizoen. / Public iCloud albums and seasonal photo selection.
