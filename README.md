# Frame TV Moments

**Nederlands** · [English](#english) · [Download develop](https://github.com/Dylan2531/Frame-TV-Moments/archive/refs/heads/develop.zip)

Maak 4K-collages voor Samsung The Frame met foto's van je NAS of een gedeeld iCloud-album. Bekijk het resultaat in je browser. Koppel de tv rechtstreeks via **Mijn televisie**.

**[Opslagbeheer](INSTALL.md#opslagbeheer)** geeft inzicht in het ruimtegebruik en de instelbare cachelimieten. De bronmap blijft alleen-lezen.

### Lokaal netwerk

De webapp, beeldverwerking en tv-bediening draaien lokaal. Alleen voor iCloud-albums gebruikt de draaiende applicatie internet. De [installatiehandleiding](INSTALL.md#netwerk-en-afscherming) beschrijft de toegestane verbindingen en de eisen aan de Linux-container.

### Zelfstandig op de NAS

Volg de [NAS-installatie](INSTALL.md#1-nas). Maak een gedeeld iCloud-album met een openbare link. Plak de link eenmalig in de webapp en kies **Opslaan en reeks maken**. De NAS controleert het album elk kwartier, ook als je Mac uitstaat. Iedereen met de link kan het album bekijken. De NAS synchroniseert zelf met de gekoppelde tv in Art Mode.

### Optioneel testen met OrbStack

Installeer [OrbStack](https://orbstack.dev/), open de app en wacht tot Docker actief is. Pak de ZIP uit en open Terminal in de map met `compose.yaml`.

```bash
bash Mac/Test.command
```

Het script bouwt de app, maakt 24 testbeelden en controleert de aanmelding en voorvertoning. Na een geslaagde test opent [de lokale testomgeving](http://127.0.0.1:8789). Log in als **frame** met het testwachtwoord uit Terminal. Alles staat apart in `.test/`. Gebruik hier alleen testbeelden. De test heeft geen koppeling met je tv nodig.

- Stoppen kan met `bash Mac/Test.command stop`. Je testinstellingen blijven bewaard.
- Bekijk fouten met `bash Mac/Test.command logs`. Bij problemen met de Docker-socket controleer je eerst `docker --context orbstack info`.
- Start opnieuw met hetzelfde startcommando. Je wachtwoord staat in `.test/password`.
- [Installatie op de NAS, The Frame en iCloud](INSTALL.md) · [Testplan](TESTING.md) · [Wijzigingen](CHANGELOG.md)

### English

Create 4K collages for Samsung The Frame from NAS photos or a shared iCloud album. Preview the results in your browser and optionally sync the JPEGs to the TV over your local network.

### Standalone NAS

Follow the [NAS setup](INSTALL.md#nas-installation). Paste the public shared iCloud album link in the web app. The NAS checks for changes every 15 minutes without a Mac. Anyone with the link can view the album.

### Optional OrbStack test

Install and open [OrbStack](https://orbstack.dev/). Wait for Docker to start. Extract the ZIP and open Terminal in the folder containing `compose.yaml`.

```bash
bash Mac/Test.command
```

The script builds the app, creates 24 sample images and checks authentication and preview access. After a successful test it opens [the local test site](http://127.0.0.1:8789). Sign in as **frame** with the test password printed in Terminal. Files are isolated in `.test/`. Use sample images only. No TV connection is required.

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
| storage.py | Opslagbudget en gecontroleerd opruimen | Storage budget and managed cleanup |
| gallery.py, icloud.py | Selectie, collages en albumimport | Selection, rendering and album imports |
| test_gallery.py, ui-test.cjs, .github/workflows/test.yml | Automatische controles | Automated checks |
| .gitignore | Houdt privébestanden buiten Git | Excludes private files from Git |
