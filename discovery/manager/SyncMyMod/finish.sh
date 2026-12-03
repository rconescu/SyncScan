#!/bin/sh
# Runs from RAM only, with no USB path or USB output descriptor.
set -u
launcher=$1
collector=$2
RAM=$3
outcome=$4
method=$5
case "$launcher:$collector" in *[!0-9:]*|'') exit 64 ;; esac
cd "$RAM" || exit 73
waited=0
while kill -0 "$launcher" 2>/dev/null || kill -0 "$collector" 2>/dev/null; do
    if [ "$waited" -ge 30 ]; then
        printf '%s\n' 'SyncScan could not confirm release of the USB.' 'Do not use a timed wait as proof of completion. Leave the USB connected and shut the parked vehicle down normally before retrieving it.' > "$RAM/notification.txt"
        outcome=failed
        break
    fi
    sleep 1
    waited=$((waited + 1))
done
if [ "$outcome" = complete ]; then
    printf '%s\n' 'SyncScan Discovery Complete' '' 'Vehicle discovery information has been collected and verified.' '' 'Safe to remove USB.' 'You may now remove the USB drive and turn off your vehicle.' > "$RAM/notification.txt"
elif [ "$outcome" = partial ]; then
    printf '%s\n' 'SyncScan Discovery Complete — With Limitations' '' 'Available system information has been collected and verified.' 'Some interfaces require additional investigation. Manager will explain the next step.' '' 'Safe to remove USB.' 'You may now remove the USB drive and turn off your vehicle.' > "$RAM/notification.txt"
elif [ ! -f "$RAM/notification.txt" ]; then
    printf '%s\n' 'SyncScan Discovery Failed' '' 'Collection or integrity verification did not finish successfully.' 'SyncScan collection processes have stopped.' 'Remove the USB after shutting the parked vehicle down normally, then return it to SyncScan Manager for a failure report.' > "$RAM/notification.txt"
fi
# The GUI reads RAM only. No "REBOOT" command is ever sent.
shown=false
if command -v utserviceutility >/dev/null 2>&1; then
    if utserviceutility popup "$RAM/notification.txt" >/dev/null 2>&1; then shown=true; fi
fi
if [ "$shown" = false ] && [ "$method" = instutility ] && command -v instutility >/dev/null 2>&1; then
    # Keep the documented installer surface showing the final message. This is
    # display activity only, not collection or access to removable storage.
    cat "$RAM/notification.txt" > /fs/tmpfs/status
    instutility </dev/null >/dev/null 2>&1 &
    display=$!
    wait "$display" 2>/dev/null || :
fi
# Do not remove a notification file while the native dialog may still use it.
exit 0
