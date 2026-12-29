[Nederlands](README.md) · **English**

# Frame TV Moments

### Samsung The Frame TV photo collages, straight from your NAS

![A collage of six holiday photos in a wooden frame on a wall](docs/images/hero.jpg)

Frame TV Moments turns your own photos into **4K collages for Art Mode on Samsung The Frame**. The app runs in Docker on your NAS, takes photos from a folder on that NAS or from a shared iCloud or Google Photos album, and puts the collages on the TV over your home network.

**[Install](INSTALL.en.md)** · [Use](docs/usage.md) · [Test](TESTING.md#english) · [Changes](CHANGELOG.md)

## What is it for?

Samsung The Frame hangs on your wall like a painting. You can show your own photos on it, but that takes manual work: picking, cropping, uploading and replacing them now and then. The same pictures soon stay up for months.

Frame TV Moments takes over. You choose once which photos you want to see and what the collages look like. After that your NAS makes a new set every day. You need no Mac, PC, Home Assistant or extra device on the TV.

## How does it work?

```mermaid
flowchart LR
    A["Photo folder on your NAS"] --> D["Frame TV Moments<br/>in Docker on your NAS"]
    B["Shared iCloud album"] --> D
    C["Shared Google Photos album"] --> D
    D -->|"4K collages over your home network"| E["Samsung The Frame<br/>in Art Mode"]
    F["Browser on phone or computer"] <-->|"view and set up"| D
```

1. **Choose photos.** Pick a folder or add shared albums.
2. **Make collages.** By default the NAS makes 16 collages a day, with 2 to 6 photos each.
3. **Show them.** When the TV is in Art Mode, the NAS sends the new set. While you are watching TV, it waits.

![The main screen with the slideshow and TV controls](docs/images/slideshow-en.jpg)

## What can it do?

### Seven layouts

Choose one style, or **Mix it up** for a different one each time. Every layout first shows a sample with your own photos. Nothing changes until you save.

![The seven layouts: Scrapbook, Floating, Mosaic, Shapes, Diagonal, Spotlight and Grid](docs/images/layouts.jpg)

### Change photo by photo

One or two new photos enter the collage at a time. The rest stay put, so the picture changes calmly.

![Animation in which one or two photos in a collage change at a time](docs/images/photo-by-photo.webp)

### Mix albums

Add up to 30 shared albums, from iPhone and Android alike. A slider for each album sets how much of the slideshow comes from it.

![Three albums with sliders at 50, 35 and 15 percent](docs/images/albums-en.jpg)

### All features

| | |
| --- | --- |
| **Photo sources** | NAS folder (JPEG, PNG, WebP and HEIC), shared iCloud and Google Photos albums |
| **Smart selection** | New photos first, then photos from the current season. By default a photo appears at most once in a set |
| **Collages** | 3840 × 2160 pixels, 1 to 6 photos, seven layouts, six backgrounds or a colour for each season |
| **Slideshow** | 1 to 60 collages, renewed every 1 to 168 hours and prepared well ahead |
| **TV** | Automatic updates in Art Mode, intervals from 30 seconds to 7 days, random order |
| **Guests** | Temporarily show 1 to 60 chosen photos or another album, then return to your normal slideshow |
| **Phone** | Works in the browser and can go on your home screen, in Dutch and English |
| **Storage** | Adjustable limits and automatic cleanup |

![The app on a phone: slideshow, albums and layouts](docs/images/phone-en.jpg)

## Your photos stay yours

- The app never changes or deletes your original photos. The photo folder is mounted read-only.
- Making collages and controlling the TV happen entirely within your home network. There are no analytics and no third-party accounts.
- The app only contacts Apple or Google for shared albums. Anyone with the link to such an album can view it.
- On the TV, the app only removes images it put there itself.

## What do you need?

- A **Samsung The Frame** with Art Mode, on the same network as your NAS
- A **NAS with Docker and Compose v2** and an Intel, AMD or 64-bit ARM processor. The guide describes a UGREEN NAS. Other brands with Docker may work too.
- A folder of photos or a shared album

**[Go to the installation guide](INSTALL.en.md)**. Just want a look? The [test version and offline demo](TESTING.md#english) need no NAS or TV.

## What has been tested?

| Part | Status on 29 December 2026 |
| --- | --- |
| App, collages and controls | Tested automatically on every change, at computer and phone sizes |
| Running on a UGREEN NAS | The app starts and can be reached. The prebuilt image is not yet confirmed there |
| Samsung The Frame | Showing collages works on a real 2024 The Frame. Removing old collages, slide intervals and random order were only tested with a simulated TV |
| iCloud album | Photos load from a real album. Mixing several albums was tested with simulated albums |
| Google Photos | Tested with one real public album of five photos, not yet from a NAS |
| Home screen and HTTPS through Tailscale | Not yet tested on real phones |

Apple, Google and Samsung offer no official interface for this use. A change on their side may require an app update.

## For developers

The server is written in Python with Pillow and pillow-heif as the only extra packages. The web page is plain HTML and JavaScript without external files.

| File | Purpose |
| --- | --- |
| `server.py`, `index.html`, `login.html`, `sessions.py` | Web server, scheduling, controls and sign-in |
| `gallery.py`, `designs.py` | Choosing photos and making collages |
| `icloud.py`, `gphotos.py` | Reading shared albums |
| `frame_tv.py`, `art_protocol.py` | Direct connection to The Frame |
| `run_local.py`, `local_net.py` | Startup and restricted network access |
| `storage.py` | Storage limits and cleanup |
| `app.webmanifest`, `sw.js`, `icon-*.png` | App on your home screen |
| `Dockerfile`, `compose*.yaml`, `.env.example`, `tailscale/` | Docker installation |
| `package_nas.py` | Builds a ZIP with only the installation files |
| `test_*.py`, `*-test.cjs`, `check.py`, `demo.py`, `offline.*`, `Mac/` | Tests, sample images and demo |

## License

The code is covered by the [MIT License](LICENSE): you may use, change and share it as long as you keep the license text. The sample photos are not included, they are under [CC BY 2.0](docs/images/CREDITS.md).

Building downloads separate components with their own licenses: Python (PSF), Pillow (MIT-CMU) and pillow-heif. The pillow-heif package contains libheif and libde265 (LGPLv3) and x265 (GPLv2). If you distribute a built image yourself, follow those licenses too.

## About the images and trademarks

The screenshots show the real app with sample photos. The paired TV, album names and photo counts per album are simulated, and the frame around the top collage is drawn. [Photo credits](docs/images/CREDITS.md).

This is an independent project, not made or endorsed by Samsung, Apple, Google or UGREEN. Samsung and The Frame are trademarks of Samsung Electronics.
