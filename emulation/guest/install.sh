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
  version=v1; package="$usb/OFFLINE.PKG"; generation=0; previous=0000000000000000000000000000000000000000000000000000000000000000
  [ "$1" = install ] || { version=v2; package="$usb/UPDATE.PKG"; generation=1; previous=$(cat "$base/v1/package.sha"); }
  stage="$base/.stage-$version"; mkdir "$stage"; chmod 700 "$stage"
  [ "$1" = install ] || cp -a "$base/v1/." "$stage/"
  /usr/bin/verify-offline "$package" /etc/syncscan-lab.key fc6aac019eddb3e54485b7ecd4b41b50488850c3a527eec6608e334f5410c086 ec1c36ff191cb246a812a96d6430f5643a68b64801b37554405be68e5a9b750c "$previous" "$generation" "$stage" > /srv/http/offline-package.json || exit 71
  digest=$(sed -n 's/.*"package_sha256":"\([0-9a-f]*\)".*/\1/p' /srv/http/offline-package.json)
  [ "${#digest}" = 64 ] || exit 71
  printf '%s\n' "$digest" > "$stage/package.sha"
  chmod 755 "$stage/syncscan"
  "$stage/syncscan" --snapshot > "$stage/health.json"
  printf '%s\n' prepared > "$base/transaction"; sync
  mv "$stage" "$base/$version"
  if [ -L "$base/current" ]; then readlink "$base/current" > "$base/previous"; fi
  ln -s "$version" "$base/pending"
  mv -Tf "$base/pending" "$base/current"
  printf '%s\n' "$version" > "$base/verified"
  printf '%s\n' verified > "$base/transaction"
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
