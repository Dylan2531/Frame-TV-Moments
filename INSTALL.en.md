[Nederlands](INSTALL.md) · **English** · [README](README.en.md)

# Install Frame TV Moments on your NAS

Seven steps put the app on your NAS and your first collage on Samsung The Frame. After that the NAS does the work. Your computer can stay off.

[1. Prepare](#1-prepare) · [2. Files](#2-put-the-files-on-the-nas) · [3. Settings](#3-fill-in-the-settings) · [4. Start](#4-start-the-app) · [5. Sign in](#5-sign-in-and-make-your-first-slideshow) · [6. Pair TV](#6-pair-samsung-the-frame) · [7. Phone](#7-add-it-to-your-phone) · [Update](#update) · [Troubleshooting](#troubleshooting)

> [!IMPORTANT]
> Only use the app on your own home network and do not open a port to the internet. The normal connection (`http://`) is not encrypted.

## 1. Prepare

Make sure you have:

- [ ] A NAS with Docker and Compose v2 or newer. On a UGREEN NAS, install **Docker** from the App Center.
- [ ] The **IP address of your NAS**, such as `192.168.1.100`. Find it in your router or in the NAS network settings.
- [ ] The **IP address of your TV**, such as `192.168.1.50`. Find it in the TV's network status or in your router.
- [ ] A folder of photos, or a [shared album](docs/usage.md#shared-albums) from iCloud or Google Photos.

Give the NAS and TV fixed IP addresses in your router. Otherwise they may lose each other later.

Choose how to install the app:

| | A. Prebuilt image | B. Build it yourself |
| --- | --- | --- |
| Compose file | `compose.image.yaml` | `compose.yaml` |
| What does the NAS do? | Downloads the app from GitHub | Builds the app from the files, which takes longer the first time |
| Who is it for? | Only people with access to the private image | Everyone |
| Updating | Redeploy the project | Replace the files and rebuild |

**Choose B.** It works for everyone, without a GitHub account. Option A is only for people who were given access to the image.

## 2. Put the files on the NAS

1. Download the [ZIP of this project](https://github.com/Dylan2531/frame-tv-moments/archive/refs/heads/main.zip) and extract it.
2. Put the contents in their own folder on your NAS, such as `docker/frame-tv-moments`. The full path is then often `/volume1/docker/frame-tv-moments`.
3. Create three empty folders in it if they do not exist yet:

| Folder | What goes in it? | Access for the app |
| --- | --- | --- |
| `photos` | Your own photos. Leave empty if you use a shared album | Read |
| `data` | Settings, sign-in and album links | Read and write |
| `output` | The finished 4K collages | Read and write |

Subfolders of `photos` can be chosen as albums in the app. To use an existing photo folder, replace `./photos` in the compose file with its full path and keep `:/app/photos:ro`. Because of `ro` the app cannot change your photos.

## 3. Fill in the settings

Copy `.env.example` to `.env`, in the same folder as the compose file. Fill in these four values:

```ini
NAS_IP=192.168.1.100
FRAME_PASSWORD=
PUID=1000
PGID=1000
```

| Value | What to enter |
| --- | --- |
| `NAS_IP` | The IP address of your NAS, not of the TV |
| `FRAME_PASSWORD` | A new, random password of 20 or more letters and digits. Fewer than 14 characters will not work |
| `PUID` and `PGID` | The numbers of the NAS user that may access the folders |

To find `PUID` and `PGID`, sign in to the NAS over SSH and type `id`. For `uid=1000(name) gid=10(admin)` enter `1000` and `10`. Give that user the access listed in step 2.

Files that start with a dot are often hidden. On a Mac, show them with Cmd + Shift + period.

## 4. Start the app

Use your NAS's Docker app or SSH. Both give the same result.

### With the UGREEN Docker app

1. **Option A only:** first sign the NAS in to GitHub once. See [below](#option-a-sign-in-to-github).
2. Open **Docker → Project** and choose **Create**.
3. Name the project, for example `frame-tv-moments`, and choose the folder from step 2 as its storage path.
4. Paste the contents of `compose.image.yaml` (option A) or `compose.yaml` (option B) into the text box.
5. If the Docker app does not read your `.env`, enter the values directly. Replace each part from `${` up to and including `}`:

   ```yaml
       user: "1000:10"
       environment:
         FRAME_DEFAULT_SOURCE: icloud
         FRAME_PASSWORD: "your-own-password"
       ports:
         - "192.168.1.100:8787:8080"
   ```

6. Choose **Deploy** and wait until the container shows as running under **Docker → Container**.

Button names may differ by version and language.

### With SSH

Go to the project folder and start the app. Some systems need `sudo` in front.

```bash
cd /volume1/docker/frame-tv-moments

# Option A: prebuilt image
docker compose -f compose.image.yaml up -d --wait

# Option B: build it yourself
docker compose up -d --build --wait
```

Use one of the two. Then check with `docker compose ps` that the status is **healthy**.

### Option A: sign in to GitHub

The image `ghcr.io/dylan2531/frame-tv-moments` is private. The NAS therefore has to sign in once with a GitHub account that has access to it.

1. On GitHub, create a [classic token](https://github.com/settings/tokens) with only the `read:packages` permission.
2. Sign in to the NAS over SSH and run this with your own GitHub name:

   ```bash
   sudo docker login ghcr.io -u YOUR-GITHUB-NAME
   ```

3. Paste the token when asked for a password.

It is not yet confirmed that the UGREEN Docker app uses this sign-in. If it reports an access error, start option A over SSH as well, with `sudo`.

## 5. Sign in and make your first slideshow

1. Open `http://NAS-IP:8787` in your browser, for example `http://192.168.1.100:8787`.
2. Sign in with the password from `FRAME_PASSWORD`.
3. Go to **Settings → Photos** and choose your photo source:
   - **NAS folder** for the photos in `photos`.
   - **Shared albums** for iCloud or Google Photos. Choose **Manage albums**, name the album and paste the public link. Then tick it. [How to create that link](docs/usage.md#shared-albums).
4. Choose a layout under **Settings → Collage**.
5. Click **Save and make slideshow**.

Start with a small album of 8 to 12 photos. If you see the collages under **Slideshow**, the installation works.

## 6. Pair Samsung The Frame

1. Turn the TV on and make sure it is on the same network as the NAS.
2. If another program or Home Assistant already syncs photos to this TV, turn that off first.
3. In the app, go to **Settings → TV** and enter the TV's IP address. **Search** is also available but does not work on every Docker network.
4. Click **Pair TV** and **accept the request on the TV**. Do so within 45 seconds.
5. Click **Test connection**.
6. Put the TV in Art Mode and choose **Sync now** under **Slideshow**.
7. Choose a **TV slide interval** and click **Apply**.

From now on the app updates the TV by itself whenever it is in Art Mode. Only **Show on TV now** can turn the TV on or interrupt what is playing. For that, enter the TV's MAC address under **More options**.

The app controls one TV per installation.

## 7. Add it to your phone

Your phone must be able to reach the NAS, so use your home Wi-Fi.

| Phone | How to do it |
| --- | --- |
| iPhone | Open the address in Safari → **Share** → **Add to Home Screen** → keep **Open as Web App** on |
| Android | Open the address in Chrome → menu → **Add to Home screen** |

On Android, `http://` usually gives you a shortcut in Chrome. A real app needs HTTPS.

<details>
<summary><strong>Optional: HTTPS with Tailscale</strong></summary>

[Tailscale](https://tailscale.com/docs/features/tailscale-serve) gives the app its own HTTPS address that only works on your devices, also away from home. Every phone needs the Tailscale app. The name `frame-tv` with your tailnet name appears in public certificate lists. The app itself stays private.

1. In the [Tailscale console under DNS](https://login.tailscale.com/admin/dns), turn on **MagicDNS** and **HTTPS Certificates**.
2. Create the folder `tailscale/state` next to the compose file.
3. Add the `tailscale` service from `compose.https.yaml` to your project. Over SSH you can do this:

   ```bash
   # Option A
   docker compose -f compose.image.yaml -f compose.https.yaml up -d
   # Option B
   docker compose -f compose.yaml -f compose.https.yaml up -d
   ```

4. Open the log of the `tailscale` container and follow the `https://login.tailscale.com/…` link within an hour.
5. Under [Machines](https://login.tailscale.com/admin/machines), turn on **Disable key expiry** for `frame-tv`. Otherwise you have to sign in again later.
6. On your phone, with Tailscale on, open `https://frame-tv.YOUR-TAILNET.ts.net` in Chrome. Sign in and choose **Install app** under **Settings → App**.

Never share the `tailscale/state` folder and keep it when updating. Another HTTPS proxy with a valid certificate also works if it sends `X-Forwarded-Proto: https`.

</details>

## Update

First copy the whole project folder. With every update, keep `.env`, `photos`, `data`, `output` and `tailscale/state`.

| Option | How to update |
| --- | --- |
| **A. Image** | Choose **Deploy** for your project, or run `docker compose -f compose.image.yaml up -d --wait`. This fetches the newest version |
| **B. Build it yourself** | Replace the app files with those from the new ZIP and run `docker compose up -d --build --wait` |

With option B, a Docker app does not always rebuild. If you still see the old version after updating, add `pull_policy: build` below `build: .` in your compose file and deploy again. If you entered your own values in `compose.yaml`, keep your own copy of it.

**Back to an earlier version:** for option A, replace `latest` with the full commit ID of that version. For option B, restore your copy and rebuild.

## Remove

First unpair the TV under **Settings → TV**. The collages stay on the TV and you delete them there yourself. Then stop the project with `docker compose down`, adding `-f compose.image.yaml` for option A, or in the Docker app. Save your original photos before you delete the project folder.

## Troubleshooting

First check the container log, in the Docker app or with `docker compose logs --tail 50`.

| What do you see? | What can you do? |
| --- | --- |
| The container keeps restarting | Check that the password has at least 14 plain characters. Then check that `PUID` and `PGID` may write to `data` and `output` |
| The page does not open | Check `NAS_IP` and use port 8787. If that port is taken, change only the number 8787 in the compose file |
| No access to the image (`denied` or `unauthorized`) | [Sign the NAS in again](#option-a-sign-in-to-github) or choose option B |
| Forgotten password | Enter a new `FRAME_PASSWORD` and deploy the project again (`up -d`). Restarting alone is not enough. Every device then has to sign in again |
| No photos appear | Check the folder, read access and chosen photo source. Open an album link in a private window to see whether it is public |
| The TV is not found | Turn the TV on and enter its IP address yourself |
| Pairing fails | Turn the TV fully on, not in standby, and accept the request on the TV. The NAS must be able to reach the TV on ports 8001 and 8002 |
| The TV gets no new collages | Put the TV in Art Mode and click **Sync now**. While you are watching TV, the app waits |
| An image does not reach the TV | The app skips it after at most 45 seconds per step and tries again later. The log names the image |
| The previous slideshow stays | Check the photo source and the limits under **Settings → Storage** |
| Other photos appear in between | Samsung's slideshow uses everything in My Photos. The app leaves images it did not put there itself |

More about albums, storage and networking is in [Using the app](docs/usage.md).
