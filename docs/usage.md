[Nederlands](gebruik.md) · **English** · [Installation](../INSTALL.en.md)

# Using Frame TV Moments

[Everyday use](#everyday-use) · [Shared albums](#shared-albums) · [Photo selection](#which-photos-does-the-app-choose) · [Layouts](#layouts-and-backgrounds) · [Rotation](#rotation) · [Guests](#guest-photos) · [TV](#tv) · [Storage](#storage) · [Network and privacy](#network-and-privacy)

## Everyday use

Switch between **Slideshow** and **Settings** at the top. Slideshow holds the buttons you use often.

| Button | What happens? |
| --- | --- |
| **Show on TV now** | Shows the set from the first collage. This can turn the TV on and interrupts what is playing |
| **Sync now** | Looks for new photos right away and updates the TV if it is in Art Mode. Without a TV this button is called **Check for new photos** |
| **Make new slideshow** | Makes new collages right away with your current settings |
| **Guest photos** | Temporarily shows other photos |
| **TV slide interval** | Sets how long one collage stays up. Click **Apply** while the TV is in Art Mode |

Settings are divided into Photos, Collage, Rotation, TV, Storage and App. Changes to photos, collage and rotation only take effect after **Save and make slideshow**. The language and sign-out are under App.

You stay signed in for 90 days, renewed on every visit. After five wrong passwords the app waits a minute.

## Shared albums

![Mixing albums with sliders](images/albums-en.jpg)

### iCloud (iPhone)

1. In Apple Photos, create a shared album, for example *Frame TV*.
2. Turn on the **public website** in the album details and copy the link.
3. Open the link in a private window. If you see the photos without signing in, it is the right link.

Links starting with `photos.icloud.com/shared/album/` or `www.icloud.com/sharedalbum/` work. A personal invitation or a temporary link to separate photos does not. The app never asks for your Apple password.

### Google Photos (Android)

1. Open the album in Google Photos.
2. Choose **Share** and then **Create link** or **Copy link**.

Links starting with `photos.app.goo.gl/` or `photos.google.com/share/` work. Videos are skipped.

### Add and mix

Choose **Settings → Photos → Shared albums → Manage albums**. Name the album, choose where it is and paste the link. You can keep up to 30 albums and tick one or more of them.

With more than one album, the sliders set how much of the slideshow comes from each. At 0% an album is left out. If an album has too few photos for its share, the others fill in.

The NAS checks for changes every 15 minutes. If an album is briefly unreachable or empty, the previous set stays.

> [!NOTE]
> Anyone with the public link can view the album. Removing an album from the app does not turn off sharing. Do that at Apple or Google.

## Which photos does the app choose?

1. **New photos first**, even if they are not from this season.
2. **Then photos from this season**, from all years. You can turn this off with **Prefer photos from this season**.
3. **Fill in** with nearby months, undated photos and other seasons if there are too few.

Photos that have not been used yet, or were used longest ago, go first. Within one set a photo appears at most once, as long as the season preference is on or you use shared albums. Where possible, a collage combines photos from different days.

Dates come from the photo itself, the file name or the album information. Winter starts in December, spring in March, summer in June and autumn in September. The app does not recognise faces, snow or beaches. The same photo in two file formats may appear twice.

From a NAS folder the app reads JPEG, PNG, WebP and HEIC up to 80 MB and 60 megapixels. Recycle bins and hidden folders are skipped.

## Layouts and backgrounds

![Choosing a layout, with a sample of your own photos](images/collage-en.jpg)

| Layout | What does it look like? | Are photos cropped? |
| --- | --- | --- |
| **Scrapbook** | Tilted prints with tape and small drawings | No |
| **Floating** | Separate cards on a soft glow | No |
| **Mosaic** | Edge-to-edge puzzle | Yes |
| **Shapes** | Arches, circles and leaves with colour | Yes |
| **Diagonal** | Slanted panels up to the edge | Yes |
| **Spotlight** | One large photo with small ones on top | Yes |
| **Grid** | Calm, straight boxes | Yes, unless you turn on **Show full photos without cropping** |
| **Mix it up** | A different one each time, except Grid | Varies |

Click **Other photos** for a different sample. Choose Linen, Gallery, White, Sage, Clay or Mist as the background, or let the colour follow the season.

With **Maximum photos per collage** you choose 1 to 6. The app varies up to that number. At 1 you see single photos.

## Rotation

| Setting | Default | What does it do? |
| --- | --- | --- |
| **Maximum slides** | 16 | How many collages a set holds, from 1 to 60 |
| **Refresh after (hours)** | 24 | How long a set lasts, from 1 to 168 hours |
| **Change one or two photos at a time** | On | The rest of the collage stays. Once every photo has been replaced, a new collage follows |

The next set is prepared one collage at a time and is ready halfway through. When photos are added, the app starts a new set and shows it once everything is ready.

The TV itself cannot change faster than every 3 minutes. At 30 seconds and 1 minute, and when changing photo by photo, the NAS therefore controls every change. **Keep the NAS running for this.**

## Guest photos

Choose **Guest photos** and then:

- **Choose individual photos**: 1 to 60 photos from your source.
- **Shared album**: a temporary album link. The app shows at most the 60 newest photos.

Tick **Make collages from my selection** if you do not want single photos. Guest mode stays on until you choose **Resume normal slideshow**, also after a restart. The app then removes the temporary link and, by default, the downloads.

## TV

- The app only updates the TV by itself in Art Mode. While you watch TV, in standby or when the status is unknown, it waits.
- **Automatically sync in Art Mode** and **Keep shuffling the collages** are under **Settings → TV → More options**.
- Turning the TV on remotely needs the TV's MAC address and does not work on every model or network.
- **View current slide** shows which collage is on the TV now, if the app recognises it.
- Old collages are only removed when the app is sure it put them there. If in doubt, they stay.
- Unpairing removes no images from the TV. Withdraw the permission on the TV itself.

The app remembers which TV you paired. If you have a different TV, or the connection keeps failing after a TV update, check the IP address, choose **Unpair** and pair again.

## Storage

**Settings → Storage** shows how much space is used. The limits are under **Limits and cleanup settings**.

| Setting | Default |
| --- | ---: |
| App maximum | 2,000 MB |
| Album downloads | 1,000 MB |
| Guest downloads | 500 MB |
| Always keep free on the NAS | 2,000 MB |
| Keep unused downloads | 7 days |
| Automatic cleanup | On |
| Clear guest downloads after the visit | On |

Allow room for two sets, because the next one is prepared while the current one plays. If a new set does not fit, the previous one stays. Raise the limit or choose fewer collages.

**Clear all downloads** does not touch your original photos or current collages. The limit is a check by the app, not a hard disk quota. Do not put your own files in `data` or `output`.

## Network and privacy

| Connection | When? |
| --- | --- |
| Your browser to the NAS, port 8787 | Always |
| NAS to TV, ports 8001, 8002 and one chosen by the TV | After pairing |
| Local search (SSDP) and wake-up (Wake-on-LAN, UDP 9) | Only at your request |
| NAS to iCloud | Only with an iCloud album |
| NAS to `photos.app.goo.gl`, `photos.google.com` and `lh3.googleusercontent.com` | Only with a Google Photos album |

Once installed, the app works entirely without internet when you use a NAS folder. The web page loads nothing from other websites. The part that processes photos may not open connections itself. A small, separate process does that and only allows the addresses above. The TV must have a local IPv4 address.

This does not replace a firewall and is not an independent security audit. The container needs a Linux system with seccomp and stops if that protection does not work.

**Keep these files private:** `.env` with your password, the `data` folder with album links and the TV pairing, and `tailscale/state`.
