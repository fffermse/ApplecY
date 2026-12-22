#!/bin/sh
# Build the small .NET Framework application with Mono, ImageMagick and zip.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
mark=../../linux/iso/includes.chroot/usr/share/applecy/icons/mark.png
convert "$mark" -resize 96x96 "$tmp/mark.png"
convert "$tmp/mark.png" -define icon:auto-resize=48,32,16 "$tmp/mark.ico"
# Target Microsoft reference assemblies, not the host Mono runtime.
refs=${NET47_REFS:?Set NET47_REFS to the Microsoft .NET Framework 4.7 reference directory}
mcs -noconfig -nostdlib -r:"$refs/mscorlib.dll" -r:"$refs/System.dll" -r:"$refs/System.Core.dll" \
  -r:"$refs/System.Drawing.dll" -r:"$refs/System.Windows.Forms.dll" -r:"$refs/System.IO.Compression.dll" -r:"$refs/System.Runtime.Serialization.dll" -r:"$refs/System.Xml.dll" -optimize+ \
  -target:winexe -resource:"$tmp/mark.png",mark.png -win32icon:"$tmp/mark.ico" \
  -out:"$tmp/Averon-Download.exe" Download.cs Window.cs Catalog.cs
zip -j -9 "$tmp/Averon-Download.zip" "$tmp/Averon-Download.exe"
mv "$tmp/Averon-Download.zip" Averon-Download.zip
