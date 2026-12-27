# Testplan / Test plan

## Nederlands

Voer `bash Mac/Test.command` uit vanuit de hoofdmap. Controleer dat je op poort 8789 werkt. Gebruik een lege testomgeving voor de eerste controle. De installatie gebruikt alleen .test, een eigen wachtwoord en het Compose-project frame-moments-test. Klik op opslaan om de reeks te vervangen.

| Stap | Verwacht resultaat |
| --- | --- |
| Eerste start | 24 unieke beelden in Studio en Horizon, met een voorvertoning |
| Kies Studio, zet seizoensvoorkeur uit en sla op | Na herladen is Studio gekozen en blijft de voorkeur uit |
| Wissel NL en EN | Teksten veranderen en ook nog niet opgeslagen instellingen blijven staan |
| Kies een andere lay-out | Eronder verschijnt een voorbeeld met foto’s uit de opgeslagen bron. De reeks blijft gelijk tot je opslaat |
| Klik op de pijltjes en miniaturen | De grote foto en teller veranderen samen |
| Kies maximaal 5 | De reeks varieert tot en met 5 foto’s per collage |
| Open de iCloud-keuze zonder link | Een nieuwe koppeling vereist een link |
| Stop en herstart | Dezelfde instellingen, beelden en hetzelfde testwachtwoord |

### Handmatige controles

Gebruik alleen testbeelden. De mappen van OrbStack zijn gescheiden van de NAS, maar een gekoppelde tv kan wel echte opdrachten ontvangen.

| Test | Verwacht resultaat |
| --- | --- |
| Kies 11 beelden in Foto's voor visite, zet collages aan met maximaal 5 en herlaad | Alle 11 gekozen beelden komen één keer voor. De visitestand blijft actief. |
| Hervat de normale reeks | De app gebruikt weer de oorspronkelijke bron en instellingen. |
| Wijzig de bewaartermijn, sla op en herlaad | De nieuwe waarde blijft bewaard. Zet daarna de oude waarde terug. |
| Maak de cache leeg in een aparte testinstallatie | Alleen gecontroleerde downloads verdwijnen. Originele foto's en de huidige collages blijven staan. |
| Gebruik een openbaar visitealbum en hervat daarna | De tijdelijke link verdwijnt bij succesvol hervatten. De normale albumlink blijft bewaard. |

Test op een echte tv eerst met **Nu synchroniseren** terwijl de tv uitstaat, tijdens tv-kijken en in Art Mode. Alleen in Art Mode mag overdracht plaatsvinden. Test **Nu tonen op tv** afzonderlijk als je de tv bewust wilt wekken. Controleer daarna of een handmatig toegevoegde foto nog aanwezig is.

De GitHub-test controleert de Docker-build op Linux, aanmelding, de voorbeeldreeks en Chromium op breedtes van 320, 390, 1280 en 1366 pixels. De schermafbeeldingen staan vijf dagen bij de workflow. Controleer een echte Mac, NAS, iCloud-link en tv afzonderlijk. Gebruik geen privéfoto's in CI.

## English

Run `bash Mac/Test.command` from the repository root. Check that you are using port 8789. Start with a fresh test directory. The test uses .test, a separate password and the frame-moments-test Compose project. Saving replaces the test slides.

| Step | Expected result |
| --- | --- |
| First launch | 24 unique images in Studio and Horizon with a preview |
| Select Studio, disable seasonal selection and save | Reload keeps Studio and the disabled preference |
| Switch NL and EN | Labels change and unsaved edits are preserved |
| Choose another layout | A sample with photos from the saved source appears below. The slides stay the same until you save |
| Use arrows and thumbnails | Preview and counter change together |
| Choose a maximum of 5 | Slides vary up to 5 photos each |
| Select iCloud without a link | A new connection requires a link |
| Stop and restart | Settings, images and test password persist |

### Manual checks

Use test images only. OrbStack isolates files, but a paired TV receives real commands. Choose 11 guest photos, enable collages with a maximum of 5 and reload. Confirm that each photo appears once and guest mode persists. Resume the normal set and check the original source. Repeat with a temporary public album. Verify that resuming removes its link.

Change retention, save, reload and restore the old value. In a separate test installation, clear the cache and check that original photos and current slides remain. Test **Sync now** with the TV off, during normal viewing and in Art Mode. Only Art Mode should allow transfer. Test **Show on TV now** separately when waking the TV is intended. Check that personal photos remain.

GitHub tests the Linux Docker build, authentication, sample slides and Chromium at widths of 320, 390, 1280 and 1366 pixels. Screenshots are retained for five days in the workflow. Verify actual Mac, NAS, iCloud and TV behaviour separately. Never use private photos in CI.

## Offline testen / Offline testing

**NL** Gebruik Python met Pillow en voer `python3 -B offline.py` uit in de projectmap. Open `.test/FrameTV-Test.html` in je browser. Of download het uitgepakte HTML-bestand uit het FrameTV-Test-artifact van een geslaagde GitHub Actions-run. De demo werkt zonder server. Kies maximaal 24 JPEG-, PNG- of WebP-bestanden. De browser verwerkt de beelden op deze pagina. Alleen testinstellingen worden lokaal bewaard als de browser dat toestaat. Herstellen keert terug naar de 24 voorbeelden. De diashow wisselt om de vier seconden. De export is een 4K-JPEG.

De demo gebruikt de echte webinterface en toont alleen de lay-out **Raster**. De browser benadert de fotoselectie en gebruikt bij eigen beelden de wijzigingsmaand. Importeer eerst en wijzig daarna de instellingen. De demo test geen server, EXIF-selectie, planning, iCloud, NAS of tv. Gebruik de volledige Docker-test voor de server.

**EN** With Python and Pillow installed, run `python3 -B offline.py` in the project directory and open `.test/FrameTV-Test.html` in your browser. Alternatively extract the FrameTV-Test artifact from a successful GitHub Actions run. No server is required. Select up to 24 JPEG, PNG or WebP images. Photos stay on this page. Only test settings persist locally if browser storage is available. Reset restores the 24 samples. The slideshow advances every four seconds. Export produces a 4K JPEG.

The demo reuses the actual UI and only shows the **Grid** layout. Browser selection approximates the server and uses the modification month for local images. Import first, then edit settings. This does not test the server, EXIF selection, scheduling, iCloud, NAS or TV. Run the Docker test for server coverage.

## Lokale verbindingen / Local connections

De Docker-build test met een gesimuleerde tv de koppeling, de WebSocket-berichten en een JPEG-overdracht. De Linux-test controleert de blokkade van nieuwe sockets en directe verbindingen en doet geen externe verzoeken. Gebruik een eigen gedeeld testalbum en controleer de werking op een echte tv vóór ingebruikname.

The Linux build verifies the socket filter and protocol using simulated devices without sending photos to an external service. Verify real hardware and Apple compatibility separately.
