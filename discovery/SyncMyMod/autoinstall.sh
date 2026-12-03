#!/bin/sh
# SyncScan discovery 0.1.0: USB-only writes, metadata-only, no vehicle requests.
# FMods runs SyncMyMod/autoinstall.sh. No persistent app installation is performed.
set -eu
PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev
export PATH
LC_ALL=C
export LC_ALL
umask 077
BASE=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
# Never allow this utility to write to APIM storage. Host fixture mode uses a
# separately generated script, never an environment-variable bypass on the USB.
case "$BASE" in /fs/usb[0-9]/SyncMyMod) ;; *) exit 64 ;; esac
[ "$(uname -s)" = QNX ] || exit 65
for needed in cksum awk mkdir mv sleep kill head rm sync; do
    command -v "$needed" >/dev/null 2>&1 || exit 69
done
# QNX 6.5 does NOT implement ulimit -f. Verify its documented byte limiter.
[ "$(printf '12' | head -c 1)" = 1 ] || exit 69
ROOT="$BASE/SyncScan-results"
[ ! -L "$ROOT" ] || exit 73
mkdir -p "$ROOT"
# Atomic directory creation prevents repeat execution and concurrent runs.
# An interrupted run is preserved for inspection; use a fresh package to retry.
mkdir "$ROOT/run-001" 2>/dev/null || exit 0
OUT="$ROOT/run-001"
mkdir "$OUT/probes"
printf 'SyncScan metadata discovery started. No vehicle commands.\n' > "$OUT/STARTED.txt"
printf 'name\texit_code\tbytes\tcrc\tpath\n' > "$OUT/index.tsv"
child=
timer=
cleanup() {
    [ -z "$child" ] || kill -TERM "$child" 2>/dev/null || :
    [ -z "$timer" ] || kill -TERM "$timer" 2>/dev/null || :
}
trap cleanup 0
trap 'exit 130' INT TERM HUP
probe() {
    name=$1
    shift
    code=0
    if ! command -v "$1" >/dev/null 2>&1; then
        printf 'Unavailable utility\n' > "$OUT/probes/$name.txt"
        code=127
    else
        status_file="$OUT/.probe-$name.status"
        # Producer owns its command and timer. The separate consumer guarantees
        # that no unbounded output reaches USB, even when RLIMIT_FSIZE is absent.
        (
            child=
            timer=
            trap cleanup 0
            trap 'exit 130' INT TERM HUP
            "$@" 2>&1 &
            child=$!
            (
                trap - 0
                sleeper=
                trap '[ -z "$sleeper" ] || kill -TERM "$sleeper" 2>/dev/null || :; exit 0' TERM INT HUP
                sleep 4 &
                sleeper=$!
                wait "$sleeper"
                kill -TERM "$child" 2>/dev/null || :
                sleep 1 &
                sleeper=$!
                wait "$sleeper"
                kill -KILL "$child" 2>/dev/null || :
            ) >/dev/null 2>&1 &
            timer=$!
            producer_code=0
            wait "$child" || producer_code=$?
            child=
            kill -TERM "$timer" 2>/dev/null || :
            wait "$timer" 2>/dev/null || :
            timer=
            [ "$producer_code" -le 255 ] || producer_code=124
            printf '%s\n' "$producer_code" > "$status_file.tmp"
            mv "$status_file.tmp" "$status_file"
        ) | head -c 131072 > "$OUT/probes/$name.txt" &
        child=$!
        wait "$child" || code=$?
        child=
        # Some shells wait only for the last pipeline process. The producer's
        # atomic receipt must also arrive; never complete a run while it is live.
        waited=0
        while [ ! -f "$status_file" ]; do
            [ "$waited" -lt 6 ] || exit 74
            sleep 1
            waited=$((waited + 1))
        done
        read producer_code < "$status_file"
        case "$producer_code" in ''|*[!0-9]*) exit 74 ;; esac
        [ "$code" -ne 0 ] || code=$producer_code
        rm -f "$status_file"
    fi
    # No filenames supplied by the target or user enter this index.
    set -- $(cksum "$OUT/probes/$name.txt")
    # At the exact byte ceiling, do not mistake a truncated successful command
    # for a complete inventory (even if its process exited before SIGPIPE).
    [ "$2" -lt 131072 ] || code=75
    printf '%s\t%s\t%s\t%s\tprobes/%s.txt\n' "$name" "$code" "$2" "$1" "$name" >> "$OUT/index.tsv"
}
probe os uname -s
probe release uname -r
probe version uname -v
probe architecture uname -m
probe resources pidin info
probe cpu pidin syspage=cpuinfo
# Short executable names only: exclude arguments, environment, open files,
# network peers and arbitrary application logs.
probe processes pidin -F %N
probe storage df -k / /proc/boot /fs/mp /fs/rwdata /fs/images
# Nonrecursive firmware directories only. Never read device nodes or personal data.
probe devices ls -1 /dev
probe ipc ls -1 /dev/name/local
probe boot_executables ls -1 /proc/boot
probe executables ls -1 /bin /usr/bin /sbin /usr/sbin /apps/bin
probe libraries ls -1 /lib /usr/lib /apps/lib
probe homebrew_tools ls -1 /fs/rwdata/dev
probe graphics ls -1 /usr/lib/graphics /usr/photon /dev/screen
probe integration ls -d /fs/mp/fordhmi/qml/hmicustomapps /fs/mp/fordhmi/qml/hmicustomapps/apps.json /fs/mp/scripts/startup_gf.sh
# Version.inf is NOT copied: extract only a strict numeric version line. No VIN,
# serial number, hardware ID command or unrecognized metadata is exported.
probe firmware awk '/^[Vv][Ee][Rr][Ss][Ii][Oo][Nn][ \t]*=[ \t]*[0-9.]+[ \t]*$/ {print}' /fs/mp/Version.inf
# Fixed capability lookup names. command -v does not execute these utilities.
printf '' > "$OUT/capabilities.tsv"
for utility in bluetooth btconfig io-bluetooth io-bt btspp rfcomm sdptool hcitool io-pkt-v4-hc io-net curl wget openssl nslookup host ping usb nicinfo dev-can canctl screen qcc ldd readelf use utserviceutility instutility; do
    if command -v "$utility" >/dev/null 2>&1; then available=true; else available=false; fi
    printf '%s\t%s\n' "$utility" "$available" >> "$OUT/capabilities.tsv"
done
printf '%s\n' '{"schema_version":1,"package_version":"0.1.0","kind":"system-metadata","run_id":"run-001","vehicle_requests":0,"persistent_changes":false,"hardware_validated":false,"integrity":"posix-cksum","completion":"complete"}' > "$OUT/manifest.json"
printf '%s\n' 'Bluetooth pairing, SPP/RFCOMM, network connectivity, TLS, CAN receive/transmit, module access and hardware identifiers remain unqualified.' 'Executable presence does not establish capability. Failed and truncated probes are retained in index.tsv. No device nodes were opened.' 'No generic system logs, firmware images, VIN, credentials, phone data, Wi-Fi configuration, process arguments or environment were collected.' > "$OUT/limitations.txt"
(
    cd "$OUT"
    cksum manifest.json index.tsv capabilities.tsv limitations.txt STARTED.txt probes/*.txt > CHECKSUMS.cksum
)
sync
printf 'Metadata collection complete. Remove USB when its activity light stops. No reboot requested by SyncScan.\n' > "$OUT/COMPLETE.txt.tmp"
mv "$OUT/COMPLETE.txt.tmp" "$OUT/COMPLETE.txt"
sync
# No popup, remount, reboot, normal-service signaling or installer UI injection.
# Completion is the USB COMPLETE.txt file; FMods screen behavior varies by version.
exit 0
