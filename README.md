# Frame TV Moments

**Nederlands** · [English](#english) · [Download develop](https://github.com/Dylan2531/Frame-TV-Moments/archive/refs/heads/develop.zip)

Maak 4K-collages voor Samsung The Frame met foto's van je NAS of een gedeeld album van iCloud of Google Foto's. Bekijk het resultaat in je browser. Koppel de tv rechtstreeks via **Instellingen → Televisie**.

**[Opslagbeheer](INSTALL.md#opslagbeheer)** geeft inzicht in het ruimtegebruik en de instelbare cachelimieten. De bronmap blijft alleen-lezen.

### Kies je installatie

| Doel | Startpunt | Wat je nodig hebt |
| --- | --- | --- |
| Dagelijks gebruik | [Installeren op de NAS](INSTALL.md#1-nas) | Docker Compose, een fotomap of een openbaar gedeeld album van iCloud of Google Foto's |
| Volledige app testen | [OrbStack-test](TESTING.md#nederlands) | Mac met OrbStack, 24 meegeleverde testbeelden |
| Alleen collages proberen | [Offline demo](TESTING.md#offline-testen--offline-testing) | Een browser en het uitgepakte HTML-bestand |

Je kunt de app zonder Mac of Home Assistant op je NAS draaien. **Nu synchroniseren** (zonder tv: **Nieuwe foto's zoeken**) controleert de bron direct en werkt een gekoppelde tv alleen bij in Art Mode. Alleen **Nu tonen op tv** mag de tv wekken of het kijken onderbreken. [Lees hoe je de tv koppelt](INSTALL.md#2-samsung-the-frame-rechtstreeks-koppelen).

Met **Foto's voor visite** kies je maximaal 60 foto's of een tijdelijk gedeeld album. Toon losse beelden of laat de app het aantal foto's per collage variëren tot het gekozen maximum. **Normale reeks hervatten** gebruikt weer je eigen instellingen.

### Lokaal netwerk

De webapp, beeldverwerking en tv-bediening draaien lokaal. Alleen voor gedeelde albums van iCloud of Google Foto's gebruikt de draaiende applicatie internet. De [installatiehandleiding](INSTALL.md#netwerk-en-afscherming) beschrijft de toegestane verbindingen en de eisen aan de Linux-container.

### Zelfstandig op de NAS

Gebruik de uitgepakte develop-ZIP of maak vanuit de projectmap met `python3 package_nas.py` een apart pakket. `Frame-TV-Moments-NAS.zip` bevat de installatiebestanden en lege gegevensmappen. Het bevat geen eigen foto's, wachtwoorden of OrbStack-script.

Volg de [NAS-installatie](INSTALL.md#1-nas). Voor een lokale bron kies je **Map op de NAS**. Liever iCloud? Maak een gedeeld iCloud-album met een openbare link. Voeg de link met een naam toe in de webapp, vink de albums aan die je wilt tonen en kies **Opslaan en reeks maken**. De NAS controleert de albums elk kwartier, ook als je Mac uitstaat. Iedereen met de link kan het album bekijken. De NAS synchroniseert zelf met de gekoppelde tv in Art Mode.

### Optioneel testen met OrbStack

Installeer [OrbStack](https://orbstack.dev/), open de app en wacht tot Docker actief is. Pak de ZIP uit en open Terminal in de map met `compose.yaml`.

```bash
bash Mac/Test.command
```

Het script bouwt de app, maakt 24 testbeelden en controleert de aanmelding en voorvertoning. Na een geslaagde test opent [de lokale testomgeving](http://127.0.0.1:8789). Log in met het testwachtwoord uit Terminal. Alles staat apart in `.test/`. Gebruik hier alleen testbeelden. De test heeft geen koppeling met je tv nodig.

- Stoppen kan met `bash Mac/Test.command stop`. Je testinstellingen blijven bewaard.
- Bekijk fouten met `bash Mac/Test.command logs`. Bij problemen met de Docker-socket controleer je eerst `docker --context orbstack info`.
- Start opnieuw met hetzelfde startcommando. Je wachtwoord staat in `.test/password`.
- [Installatie op de NAS, The Frame en iCloud](INSTALL.md) · [Testplan](TESTING.md) · [Wijzigingen](CHANGELOG.md)

### English

Create 4K collages for Samsung The Frame from NAS photos or a shared iCloud or Google Photos album. Preview the results in your browser and optionally sync the JPEGs to the TV over your local network.

### Standalone NAS

Follow the [NAS setup](INSTALL.md#nas-installation). Add one or more public shared iCloud or Google Photos albums by name in the web app and tick the ones to show. The NAS checks for changes every 15 minutes without a Mac. Anyone with the link can view the album.

For a local library, choose the NAS folder instead. Run `python3 package_nas.py` in the repository to build `Frame-TV-Moments-NAS.zip` with empty data folders. Use the full repository for OrbStack or the [offline demo](TESTING.md#offline-testen--offline-testing).

[Pair a single Frame](INSTALL.md#pair-samsung-the-frame-directly) over your LAN. **Sync now** checks the source and transfers slides only in Art Mode. Only **Show on TV now** may wake the TV. Guest mode supports up to 60 selected photos or a temporary iCloud album. [Storage](INSTALL.md#storage) controls cache size and retention. The running app uses internet for iCloud only. See [runtime networking](INSTALL.md#runtime-networking) for build requirements and limitations.

### Optional OrbStack test

Install and open [OrbStack](https://orbstack.dev/). Wait for Docker to start. Extract the ZIP and open Terminal in the folder containing `compose.yaml`.

```bash
bash Mac/Test.command
```

The script builds the app, creates 24 sample images and checks authentication and preview access. After a successful test it opens [the local test site](http://127.0.0.1:8789). Sign in with the test password printed in Terminal. Files are isolated in `.test/`. Use sample images only. No TV connection is required.

- Stop with `bash Mac/Test.command stop`. Settings are preserved.
- Check errors with `bash Mac/Test.command logs`. For socket errors, check `docker --context orbstack info` first.
- Run the start command again to restart. The password is stored in `.test/password`.
- [NAS, The Frame and iCloud installation](INSTALL.md#english) · [Testing](TESTING.md#english) · [Changes](CHANGELOG.md)

### Projectbestanden / Project files

| Bestand / File | Nederlands | English |
| --- | --- | --- |
| Dockerfile, .dockerignore | Bouw en tests | Build and tests |
| compose.yaml, .env.example | NAS-configuratie | NAS configuration |
| compose.test.yaml, Mac/Test.command | Afzonderlijke Mac-test | Isolated Mac test |
| demo.py, check.py | Testbeelden en servercontrole | Fixtures and server checks |
| index.html, server.py | Beheer, planning en voorvertoningen | UI, scheduling and previews |
| frame_tv.py, art_protocol.py | Eigen lokale Samsung-koppeling | Local Samsung client |
| run_local.py, local_net.py, test_network.py | Netwerkisolatie en controles | Network isolation and tests |
| login.html, sessions.py | Inlogpagina en aanmelding | Sign-in page and sessions |
| compose.https.yaml, tailscale/config/serve.json | HTTPS via Tailscale voor Android | HTTPS through Tailscale for Android |
| app.webmanifest, sw.js, icon-*.png | Installeren op je telefoon | Phone installation |
| storage.py | Opslagbudget en gecontroleerd opruimen | Storage budget and managed cleanup |
| designs.py | Lay-outs voor de collages | Collage designs |
| gallery.py, icloud.py, gphotos.py | Selectie, collages en albumimport | Selection, rendering and album imports |
| test_gallery.py, ui-test.cjs, .github/workflows/test.yml | Automatische controles | Automated checks |
| package_nas.py | NAS-installatiepakket maken | Build the NAS archive |
| offline.py, offline.js, offline-test.cjs | Zelfstandige demo en browsertest | Offline demo and browser test |
| .gitignore | Houdt privébestanden buiten Git | Excludes private files from Git |
