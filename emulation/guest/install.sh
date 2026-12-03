#!/bin/sh
# Reference Linux lifecycle using a cross-built production executable.
# This is not the FMods/QNX installer and cannot modify a physical APIM.
set -eu
base=/mnt/internal/releases
usb=/mnt/usb
mkdir -p "$base"
case "$1" in
 install|update)
  available=$(df -Pk /mnt/internal | awk 'END {print $4}')
  [ "$available" -gt 8192 ] || exit 70
  cd "$usb"; sha256sum -c PACKAGE.SHA || exit 71
  version=v1; [ "$1" = install ] || version=v2
  mkdir -p "$base/$version"
  tar xzf "$usb/PACKAGE.TGZ" -C "$base/$version"
  "$base/$version/syncscan" --snapshot > "$base/$version/health.json"
  if [ -L "$base/current" ]; then readlink "$base/current" > "$base/previous"; fi
  ln -s "$version" "$base/pending"
  mv -Tf "$base/pending" "$base/current"
  printf '%s\n' "$version" > "$base/verified"
  sync
  ;;
 interrupted-update)
  [ -f "$base/verified" ]; cat "$base/verified" > "$base/previous"
  mkdir -p "$base/broken"; echo incomplete > "$base/broken/syncscan"
  ln -s broken "$base/pending"; mv -Tf "$base/pending" "$base/current"
  echo pending > "$base/unresolved"; sync
  ;;
 recover)
  if [ ! -f "$base/unresolved" ]; then exit 0; fi
  version=$(cat "$base/previous")
  case "$version" in v1|v2) ;; *) exit 72;; esac
  "$base/$version/syncscan" --snapshot >/dev/null
  ln -s "$version" "$base/pending"; mv -Tf "$base/pending" "$base/current"
  rm "$base/unresolved"; sync
  ;;
 uninstall)
  [ ! -e "$base/unresolved" ]; rm -f "$base/current"; sync
  ;;
 low-storage)
  # Exercise a real bounded full-filesystem failure on a separate tiny tmpfs.
  mkdir -p /mnt/limited
  mount -t tmpfs -o size=64k tmpfs /mnt/limited
  if dd if=/dev/zero of=/mnt/limited/full bs=4096 count=32 2>/dev/null; then umount /mnt/limited; exit 73; fi
  umount /mnt/limited
  ;;
 *) exit 64;;
esac
