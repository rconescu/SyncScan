#!/bin/sh
# SyncScan Manager discovery 0.2.0. No persistent installation or vehicle TX.
set -eu
PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev
export PATH
BASE=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
case "$BASE" in /fs/usb[0-9]/SyncMyMod) ;; *) exit 64 ;; esac
[ "$(uname -s)" = QNX ] || exit 65
read collection < "$BASE/collection.id"
case "$collection" in ''|*[!a-f0-9-]*) exit 64 ;; esac
[ "${#collection}" -eq 36 ] || exit 64
RAM="/fs/tmpfs/syncscan-$collection"
[ ! -L "$RAM" ] || exit 73
umask 077
mkdir "$RAM" || exit 73
# Only our small notification/collector scripts enter volatile storage. No Ford
# binary, image, persistent service, startup hook or firmware is installed.
cp "$BASE/collector.sh" "$BASE/finish.sh" "$RAM/"
launcher=$$
(cd "$RAM"; exec sh "$RAM/collector.sh" "$BASE" "$launcher" "$RAM") &
collector=$!
code=0
wait "$collector" || code=$?
# The RAM notifier waits for THIS process to disappear before announcing removal.
exit "$code"
