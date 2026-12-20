#!/bin/sh
# Build the small .NET Framework application with Mono, ImageMagick and zip.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
mark=../../linux/iso/includes.chroot/usr/share/applecy/icons/mark.png
convert "$mark" -resize 96x96 "$tmp/mark.png"
convert "$tmp/mark.png" -define icon:auto-resize=48,32,16 "$tmp/mark.ico"
mcs -r:System.Drawing -r:System.Windows.Forms -r:System.IO.Compression -optimize+ \
  -target:winexe -resource:"$tmp/mark.png",mark.png -win32icon:"$tmp/mark.ico" \
  -out:"$tmp/Averon-Download.exe" Download.cs Window.cs
zip -j -9 "$tmp/Averon-Download.zip" "$tmp/Averon-Download.exe"
mv "$tmp/Averon-Download.zip" Averon-Download.zip
