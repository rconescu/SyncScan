#!/bin/sh
# Minimal, read-only homebrew entry test 0.5.3. Not comprehensive discovery.
# No sourced USB code, persistent writes, installation, cleanup or vehicle I/O.
PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev
export PATH
umask 077
case "$0" in */autoinstall.sh) BASE=${0%/*} ;; *) exit 64 ;; esac
case "$BASE" in /fs/usb[0-9]/SyncMyMod) ;; *) exit 64 ;; esac
[ ! -L "$BASE" ] || exit 73
OUT="$BASE/SyncScan-entry-test"
[ ! -e "$OUT" ] && [ ! -L "$OUT" ] || exit 73
# Record execution before optional utilities, version checks, df or notifications.
# Fixed <256-byte evidence is the only pre-capacity write. Never overwrite a run.
mkdir "$OUT" 2>/dev/null || exit 74
printf '%s\n' 'SyncScan homebrew entry test started.' 'Shell entry executed; USB write succeeded. No radio or vehicle settings changed.' > "$OUT/STARTED.txt" || exit 74
fail() {
    printf '%s\n' "$1" 'Comprehensive discovery was not started. No safe-removal claim is made.' > "$OUT/FAILED.txt" 2>/dev/null
    exit 78
}
for needed in head sleep kill df awk sync; do
    command -v "$needed" >/dev/null 2>&1 || fail "Required bounded-report utility unavailable: $needed"
done
# Every external observation has a 3-second deadline and 1KiB output cap.
bounded() {
    (
        "$@" 2>/dev/null & child=$!
        (
            timer=
            trap '[ -z "$timer" ] || kill "$timer" 2>/dev/null; [ -z "$timer" ] || wait "$timer" 2>/dev/null; exit 0' TERM INT HUP
            sleep 2 & timer=$!; wait "$timer"; kill -TERM "$child" 2>/dev/null
            sleep 1 & timer=$!; wait "$timer"; kill -KILL "$child" 2>/dev/null
        ) >/dev/null 2>&1 & watchdog=$!
        code=0; wait "$child" || code=$?
        kill "$watchdog" 2>/dev/null; wait "$watchdog" 2>/dev/null
        printf '\nSYNCSCAN_EXIT %s\n' "$code"
    ) | head -c 1024
}
bounded df -k "$BASE" | awk '$4 ~ /^[0-9]+$/ && $4 >= 2048 {space=1} $1 == "SYNCSCAN_EXIT" && $2 == 0 {done=1} END {exit !(space && done)}' || fail 'USB free space could not be verified.'
{
    printf 'system\n'; bounded uname -s
    printf 'release\n'; bounded uname -r
    printf 'architecture\n'; bounded uname -m
    printf 'effective_uid\n'; bounded id -u
    printf 'tools_version_not_liveness_proof\n'
    if [ -f /fs/rwdata/dev/mods_tools.txt ] && [ ! -L /fs/rwdata/dev/mods_tools.txt ]; then
        bounded awk '/^(FMODS_TOOLS|MODS_TOOLS)_[0-9]+([.][0-9]+)*$/ {print}' /fs/rwdata/dev/mods_tools.txt
    else printf 'unavailable\n'; fi
    printf 'installer_file_not_liveness_proof\n'
    if [ -f /fs/mp/scripts/usb_installer.sh ] && [ ! -L /fs/mp/scripts/usb_installer.sh ]; then bounded cksum /fs/mp/scripts/usb_installer.sh; else printf 'unavailable\n'; fi
    printf 'notification_tools\n'
    for needed in instutility utserviceutility; do
        if command -v "$needed" >/dev/null 2>&1; then printf '%s available\n' "$needed"; else printf '%s unavailable\n' "$needed"; fi
    done
} > "$OUT/report.txt" || fail 'USB report write failed.'
# Genuine Tools 3.5 and Fingerprint 2.4 scripts document this status surface.
# Do not launch an unqualified native utility or retain background processes.
# If an existing renderer exposes a regular status file, attempt a bounded
# builtin-only message. No filename or text is read from the radio.
if [ -f /fs/tmpfs/status ] && [ ! -L /fs/tmpfs/status ]; then
    printf '%s\n' 'SyncScan entry test recorded. Shut SYNC down normally before removing USB.' > /fs/tmpfs/status
    printf '%s\n' 'Existing status surface written; display not verified.' > "$OUT/notification.txt"
else printf '%s\n' 'No existing notification surface. Display not verified.' > "$OUT/notification.txt"; fi
printf '%s\n' 'Entry test finished. Comprehensive discovery remains disabled.' 'Installer operation/version and touchscreen feedback require review.' 'Leave USB connected, shut the parked vehicle down normally and open the driver door. Confirm SYNC has fully switched off before removing USB.' > "$OUT/RESULT.txt" || fail 'USB final report write failed.'
bounded sync | awk '$1 == "SYNCSCAN_EXIT" && $2 == 0 {done=1} END {exit !done}' || fail 'USB flush did not complete.'
exit 0
