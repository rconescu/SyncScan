#!/bin/sh
# SyncScan Manager discovery 0.5.2. No persistent installation or vehicle TX.
set -eu
PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev
export PATH
BASE=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
case "$BASE" in /fs/usb[0-9]/SyncMyMod) ;; *) exit 64 ;; esac
read collection < "$BASE/collection.id"
read package < "$BASE/package.id"
read profile < "$BASE/profile.id"
for id in "$collection" "$package" "$profile"; do
    case "$id" in ''|*[!a-f0-9-]*) exit 64 ;; esac
    [ "${#id}" -eq 36 ] || exit 64
done
case "$collection" in ''|*[!a-f0-9-]*) exit 64 ;; esac
[ "${#collection}" -eq 36 ] || exit 64
# Bootstrap is read-only until minimal capacity is established. Capture at most
# 2048 bytes; a timed-out/truncated command cannot pass this prerequisite.
bootstrap_metadata() {
    (
        "$@" 2>/dev/null &
        boot_child=$!
        (
            boot_sleep=
            trap '[ -z "$boot_sleep" ] || kill -TERM "$boot_sleep" 2>/dev/null || :; [ -z "$boot_sleep" ] || wait "$boot_sleep" 2>/dev/null || :; exit 0' TERM INT HUP
            (trap - 0; trap - TERM INT HUP; exec sleep 4) & boot_sleep=$!; wait "$boot_sleep" || :
            kill -TERM "$boot_child" 2>/dev/null || :
            (trap - 0; trap - TERM INT HUP; exec sleep 1) & boot_sleep=$!; wait "$boot_sleep" || :
            kill -KILL "$boot_child" 2>/dev/null || :
        ) >/dev/null 2>&1 &
        boot_timer=$!
        boot_code=0
        wait "$boot_child" || boot_code=$?
        kill -TERM "$boot_timer" 2>/dev/null || :
        wait "$boot_timer" 2>/dev/null || :
        printf '\nSYNCSCAN_BOOT_EXIT %s\n' "$boot_code"
    ) | head -c 2048
}
bootstrap_failure() {
    # Fixed bounded failure evidence on the originating USB only. Never replace
    # an earlier collection, create internal logs or claim safe removal.
    boot_out="$BASE/SyncScan-results/run-001"
    if [ ! -L "$BASE/SyncScan-results" ] && [ ! -e "$boot_out" ]; then
        mkdir -p "$boot_out" 2>/dev/null || exit 70
        printf '%s\n' 'SyncScan storage preflight refused to start collection.' 'Private RAM capacity, bounded inventory or retained notification limit could not be verified.' 'No internal cleanup or vehicle request occurred. Shut the parked vehicle down normally, then return USB to Manager.' > "$boot_out/FAILED.txt" 2>/dev/null || :
        bootstrap_metadata sync >/dev/null 2>&1 || :
    fi
    exit 70
}
# Mandatory fail-closed prerequisite qualification. The retained legacy
# collector below is inactive until a documented operational contract is qualified.
. "$BASE/prerequisites.sh"
exit 78

for needed in cp df awk head ls mkdir sync sleep kill; do command -v "$needed" >/dev/null 2>&1 || bootstrap_failure; done
bootstrap_metadata df -k "$BASE" | awk -v origin="${BASE%/SyncMyMod}" '$NF == origin && $4 ~ /^[0-9]+$/ && $4 >= 2048 {usb=1} $1 == "SYNCSCAN_BOOT_EXIT" && $2 == 0 {finished=1} END {exit !(usb && finished)}' || bootstrap_failure
bootstrap_metadata df -k /fs/tmpfs | awk '$NF == "/fs/tmpfs" && $4 ~ /^[0-9]+$/ && $4 >= 256 {capacity=1} $1 == "SYNCSCAN_BOOT_EXIT" && $2 == 0 {finished=1} END {exit !(capacity && finished)}' || bootstrap_failure
# Completed dialogs may still read their RAM files, so preserve them. Refuse
# further staging rather than accumulate unbounded per-collection folders.
bootstrap_metadata ls -1 /fs/tmpfs | awk '/^syncscan-[a-f0-9-]+$/ {owned++} $1 == "SYNCSCAN_BOOT_EXIT" && $2 == 0 {finished=1} END {exit !(finished && owned < 4)}' || bootstrap_failure
RAM="/fs/tmpfs/syncscan-$collection"
[ ! -L "$RAM" ] || exit 73
umask 077
mkdir "$RAM" || exit 73
printf '%s\n%s\n%s\n' "$collection" "$package" "$profile" > "$RAM/identity"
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
