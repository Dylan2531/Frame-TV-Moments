# Testplan / Test plan

## Nederlands

Voer `bash Mac/Test.command` uit vanuit de hoofdmap. Controleer dat je op poort 8788 werkt. Gebruik een lege testomgeving voor de eerste controle. De installatie gebruikt alleen .test, een eigen wachtwoord en het Compose-project frame-moments-test. Klik op opslaan om de reeks te vervangen.

| Stap | Verwacht resultaat |
| --- | --- |
| Eerste start | 24 unieke beelden in Studio en Horizon, met een voorvertoning |
| Kies Studio, zet seizoensvoorkeur uit en sla op | Na herladen is Studio gekozen en blijft de voorkeur uit |
| Wissel NL en EN | Teksten veranderen en ook nog niet opgeslagen instellingen blijven staan |
| Klik op de pijltjes en miniaturen | De grote foto en teller veranderen samen |
| Vink alle aantallen uit | Opslaan geeft een melding en de reeks blijft staan |
| Open de iCloud-keuze zonder link | Een nieuwe koppeling vereist een link |
| Stop en herstart | Dezelfde instellingen, beelden en hetzelfde testwachtwoord |

Op macOS controleert GitHub de syntaxis van het startscript, bouwt het de Foto’s-hulp en verifieert het de lokale ondertekening. OrbStack zelf vereist een aparte test op de Mac.

De GitHub-test controleert de Docker-build op Linux, aanmelding, de voorbeeldreeks en Chromium op breedtes van 320, 390, 1280 en 1366 pixels. De schermafbeeldingen staan vijf dagen bij de workflow. Controleer een echte Mac, NAS, iCloud-link en tv afzonderlijk. Gebruik geen privéfoto's in CI.

## English

Run `bash Mac/Test.command` from the repository root. Check that you are using port 8788. Start with a fresh test directory. The test uses .test, a separate password and the frame-moments-test Compose project. Saving replaces the test slides.

| Step | Expected result |
| --- | --- |
| First launch | 24 unique images in Studio and Horizon with a preview |
| Select Studio, disable seasonal selection and save | Reload keeps Studio and the disabled preference |
| Switch NL and EN | Labels change and unsaved edits are preserved |
| Use arrows and thumbnails | Preview and counter change together |
| Clear all photo counts | A validation message appears and slides remain |
| Select iCloud without a link | A new connection requires a link |
| Stop and restart | Settings, images and test password persist |

On macOS, GitHub checks launcher syntax, builds the Photos helper and verifies the local signature. OrbStack itself requires a separate test on your Mac.

GitHub tests the Linux Docker build, authentication, sample slides and Chromium at widths of 320, 390, 1280 and 1366 pixels. Screenshots are retained for five days in the workflow. Verify actual Mac, NAS, iCloud and TV behaviour separately. Never use private photos in CI.

## Offline testen / Offline testing

**NL** Gebruik Python met Pillow en voer `python3 -B offline.py` uit in de projectmap. Open `.test/FrameTV-Test.html` in je browser. Of download het uitgepakte HTML-bestand uit het FrameTV-Test-artifact van een geslaagde GitHub Actions-run. De demo werkt zonder server. Kies maximaal 24 JPEG-, PNG- of WebP-bestanden. De browser verwerkt de beelden op deze pagina. Alleen testinstellingen worden lokaal bewaard als de browser dat toestaat. Herstellen keert terug naar de 24 voorbeelden. De diashow wisselt om de vier seconden. De export is een 4K-JPEG.

De demo gebruikt de echte webinterface en indelingen. De browser benadert de fotoselectie en gebruikt bij eigen beelden de wijzigingsmaand. Importeer eerst en wijzig daarna de instellingen. De demo test geen server, EXIF-selectie, planning, weer, iCloud, NAS of tv. Gebruik de volledige Docker-test voor de server.

**EN** With Python and Pillow installed, run `python3 -B offline.py` in the project directory and open `.test/FrameTV-Test.html` in your browser. Alternatively extract the FrameTV-Test artifact from a successful GitHub Actions run. No server is required. Select up to 24 JPEG, PNG or WebP images. Photos stay on this page. Only test settings persist locally if browser storage is available. Reset restores the 24 samples. The slideshow advances every four seconds. Export produces a 4K JPEG.

The demo reuses the actual UI and layouts. Browser selection approximates the server and uses the modification month for local images. Import first, then edit settings. This does not test the server, EXIF selection, scheduling, weather, iCloud, NAS or TV. Run the Docker test for server coverage.
