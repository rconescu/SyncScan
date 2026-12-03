# Injected into the RAM collector. Bounded metadata only; never internal cleanup.
MAX_OUTPUT_BYTES=1048576
MAX_FILE_BYTES=32768
MAX_SECONDS=180
USB_RESERVE_KIB=2048
usb_device=
usb_mount=${BASE%/SyncMyMod}
# The only bootstrap metadata staging is at most 4096 bytes in private RAM.
# Every df process and its watchdog is reaped before continuing.
usb_space() {
    (
        df -k "$BASE" 2>/dev/null &
        fs_child=$!
        (
            sleeper=
            trap '[ -z "$sleeper" ] || kill -TERM "$sleeper" 2>/dev/null || :; [ -z "$sleeper" ] || wait "$sleeper" 2>/dev/null || :; exit 0' TERM INT HUP
            (trap - 0; trap - TERM INT HUP; exec sleep 4) &
            sleeper=$!
            wait "$sleeper" || :
            kill -TERM "$fs_child" 2>/dev/null || :
            (trap - 0; trap - TERM INT HUP; exec sleep 1) &
            sleeper=$!
            wait "$sleeper" || :
            kill -KILL "$fs_child" 2>/dev/null || :
        ) >/dev/null 2>&1 &
        fs_timer=$!
        fs_code=0
        wait "$fs_child" || fs_code=$?
        kill -TERM "$fs_timer" 2>/dev/null || :
        wait "$fs_timer" 2>/dev/null || :
        printf '%s\n' "$fs_code" > "$RAM/df.status"
    ) | head -c 4096 > "$RAM/df.txt"
    waits=0
    while [ ! -f "$RAM/df.status" ]; do
        [ "$waits" -lt 6 ] || return 1
        sleep 1
        waits=$((waits + 1))
    done
    read fs_code < "$RAM/df.status"
    rm -f "$RAM/df.status"
    [ "$fs_code" = 0 ] || return 1
    # Fail closed on wrapped/unknown layouts. Never mistake a root filesystem
    # left beneath an unmounted USB path for the originating USB volume.
    line=$(awk -v mount="$usb_mount" 'NF >= 5 && $2 ~ /^[0-9]+$/ && $3 ~ /^[0-9]+$/ && $4 ~ /^[0-9]+$/ && $NF == mount {print $1 " " $4; found++} END {if (found != 1) exit 1}' "$RAM/df.txt") || return 1
    set -- $line
    [ "$#" -eq 2 ] || return 1
    [ -z "$usb_device" ] || [ "$usb_device" = "$1" ] || return 1
    for usb_identity_file in collection package profile; do
        [ -f "$BASE/$usb_identity_file.id" ] && [ ! -L "$BASE/$usb_identity_file.id" ] || return 1
    done
    current_collection=$(head -c 37 "$BASE/collection.id" 2>/dev/null) || return 1
    current_package=$(head -c 37 "$BASE/package.id" 2>/dev/null) || return 1
    current_profile=$(head -c 37 "$BASE/profile.id" 2>/dev/null) || return 1
    [ "$current_collection" = "$expected_collection" ] && [ "$current_package" = "$expected_package" ] && [ "$current_profile" = "$expected_profile" ] || return 1
    usb_device=$1
    usb_available_kib=$2
    [ "$usb_available_kib" -ge "$USB_RESERVE_KIB" ] || return 1
    [ -d "$BASE" ] && [ ! -L "$BASE" ] || return 1
}
check_budget() {
    usb_space || return 1
    now=$(date +%s 2>/dev/null || printf 0)
    case "$now" in ''|*[!0-9]*) return 1 ;; esac
    [ "$start" -gt 0 ] && [ "$now" -ge "$start" ] && [ "$((now - start))" -lt "$MAX_SECONDS" ] || return 1
    [ "$output_bytes" -le "$MAX_OUTPUT_BYTES" ] || return 1
}

storage_stream() {
    if [ "$1" = installed_packages ]; then
        # Public package identifiers only; no filenames outside this narrow
        # version-marker shape leave the target, and no file content is read.
        exec awk 'length($0) <= 48 && /^[A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9]-[0-9][0-9][A-Z][0-9][0-9][0-9]-[A-Z0-9]+([.]inf|_Version[.]inf)?$/ {print}'
    elif [ "$1" = package_images ]; then
        exec awk '/^(apps|syncapp|voice|gracenotes|map|nav_voice|navimap|ext)[.]img$/ {print}'
    elif [ "$1" = executable_abi ]; then
        # od receives a fixed -N64 request. Retain hexadecimal header bytes only.
        exec awk '/^[ \t0-9a-fA-F]+$/ {print}'
    elif [ "$1" = storage_mounts ]; then
        # Filter before any mount output reaches USB. No network mounts, options
        # or source details outside the fixed internal-path allowlist retained.
        exec awk '
            $2 == "on" && $3 ~ /^\/(fs\/(rwdata|images|Nuance|mp|tmpfs)|proc\/boot)$/ {
                source="unidentified-source"; fs="unknown"
                if ($1 ~ /^\/dev\/[A-Za-z0-9_.\/+~-]+$/) source=$1
                if ($4 == "type" && $5 ~ /^[A-Za-z0-9_-]+$/ && length($5) <= 24) fs=$5
                print source " on " $3 " type " fs
            }'
    else
        exec cat
    fi
}

inventory_safe() {
    awk '$NF == "/fs/tmpfs" && $2 ~ /^[0-9]+$/ && $4 ~ /^[0-9]+$/ && $4 >= 256 {ram=1}
         $NF == "/fs/rwdata" && $2 ~ /^[0-9]+$/ && $2 > 0 && $4 ~ /^[0-9]+$/ && $4 > 0 {data=1}
         $NF ~ /^\/fs\/(rwdata|images|Nuance|mp|tmpfs)$/ && $4 ~ /^[0-9]+$/ && $4 == 0 {critical=1}
         END {exit !(ram && data && !critical)}' "$1"
}
