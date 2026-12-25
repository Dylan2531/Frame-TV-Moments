#!/bin/bash
set -eu
cd "$(dirname "$0")"
dir=FrameAlbum.app/Contents
mkdir -p "$dir/MacOS"
cat > "$dir/Info.plist" <<'PLIST'
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>FrameAlbum</string>
<key>CFBundleIdentifier</key><string>nl.local.framegallery.album</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>LSUIElement</key><true/>
<key>NSPhotoLibraryUsageDescription</key><string>Kopieert foto's uit je gekozen album naar de gekozen map op je NAS. / Copies photos from your selected album to your NAS folder.</string>
</dict></plist>
PLIST
swiftc -swift-version 5 Album.swift -o "$dir/MacOS/FrameAlbum"
codesign --force --sign - FrameAlbum.app
