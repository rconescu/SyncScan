#!/bin/sh
set -eu
PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev
export PATH
LC_ALL=C
export LC_ALL
umask 077
BASE=$1
launcher=$2
RAM=$3
case "$BASE" in /fs/usb[0-9]/SyncMyMod) ;; *) exit 64 ;; esac
cd "$RAM"
start=$(date +%s 2>/dev/null || printf 0)
case "$start" in ''|*[!0-9]*) exit 69 ;; esac
output_bytes=0
{
    read expected_collection
    read expected_package
    read expected_profile
} < "$RAM/identity"
@STORAGE_FUNCTIONS@
OUT=
child=
timer=
gui=
deadline=
method=unavailable
completed=0
total=18

cleanup() {
    [ -z "$child" ] || kill -TERM "$child" 2>/dev/null || :
    [ -z "$timer" ] || kill -TERM "$timer" 2>/dev/null || :
}
stop_deadline() {
    if [ -n "$deadline" ]; then
        kill -TERM "$deadline" 2>/dev/null || :
        wait "$deadline" 2>/dev/null || :
        deadline=
    fi
}
stop_gui() {
    if [ -n "$gui" ]; then
        kill -TERM "$gui" 2>/dev/null || :
        sleep 1
        kill -KILL "$gui" 2>/dev/null || :
        wait "$gui" 2>/dev/null || :
        gui=
    fi
}
notify_finish() {
    # Passing strings and PIDs only. No USB path is passed to the RAM notifier.
    (cd "$RAM"; exec sh "$RAM/finish.sh" "$launcher" "$$" "$RAM" "$1" "$method") </dev/null >/dev/null 2>&1 &
}
failure() {
    trap - 0
    cleanup
    stop_deadline
    stop_gui
    wait
    if [ -n "$OUT" ] && usb_space; then printf '%s\n' 'Collection failed. Return this USB to SyncScan Manager. No vehicle requests were made.' > "$OUT/FAILED.txt" 2>/dev/null || :; fi
    sync 2>/dev/null || :
    notify_finish failed
    exit 1
}
trap failure 0
trap 'exit 130' INT TERM HUP
collector_pid=$$
(
    sleeper=
    trap - 0
    trap '[ -z "$sleeper" ] || kill -TERM "$sleeper" 2>/dev/null || :; [ -z "$sleeper" ] || wait "$sleeper" 2>/dev/null || :; exit 0' TERM INT HUP
    (trap - 0; trap - TERM INT HUP; exec sleep "$MAX_SECONDS") &
    sleeper=$!
    # Guard wait: Korn errexit must not exit before the cancellation trap runs.
    wait "$sleeper" || :
    kill -TERM "$collector_pid" 2>/dev/null || :
) </dev/null >/dev/null 2>&1 &
deadline=$!
if command -v instutility >/dev/null 2>&1 && [ ! -L /fs/tmpfs/status ] && { [ ! -e /fs/tmpfs/status ] || [ -f /fs/tmpfs/status ]; }; then
    printf 'DEV SyncScan Discovery\n' > /fs/tmpfs/status
    (cd "$RAM"; exec instutility) </dev/null >/dev/null 2>&1 &
    gui=$!
    method=instutility
elif command -v utserviceutility >/dev/null 2>&1; then
    method=popup
    printf '%s\n' 'SyncScan starting' 'Collecting system information. A final dialog will confirm when removal is safe.' > "$RAM/starting.txt"
    utserviceutility popup "$RAM/starting.txt" </dev/null >/dev/null 2>&1 &
    gui=$!
fi
usb_space || exit 74
ROOT="$BASE/SyncScan-results"
[ ! -L "$ROOT" ] || exit 73
mkdir -p "$ROOT"
mkdir "$ROOT/run-001" 2>/dev/null || exit 0
OUT="$ROOT/run-001"
mkdir "$OUT/probes"
printf 'SyncScan Manager discovery started. No vehicle commands.\n' > "$OUT/STARTED.txt"
printf 'name\texit_code\tbytes\tcrc\tpath\n' > "$OUT/index.tsv"
printf 'completed\ttotal\tactivity\telapsed_seconds\n' > "$OUT/status.tsv"
phase() {
    check_budget || exit 74
    elapsed=unavailable
    if [ "$start" -gt 0 ]; then
        current=$(date +%s 2>/dev/null || printf 0)
        case "$current" in ''|*[!0-9]*) ;; *) elapsed=$((current - start)) ;; esac
    fi
    printf '%s\t%s\t%s\t%s\n' "$completed" "$total" "$1" "$elapsed" >> "$OUT/status.tsv"
    if [ "$method" = instutility ]; then
        printf '%s (%s of %s completed; elapsed %s seconds)\n' "$1" "$completed" "$total" "$elapsed" > /fs/tmpfs/status
    fi
    completed=$((completed + 1))
}
phase 'SyncScan starting'
phase 'Checking system compatibility'
for needed in cksum awk mkdir mv sleep kill head rm sync date df cat; do command -v "$needed" >/dev/null 2>&1 || exit 69; done
[ "$(printf '12' | head -c 1)" = 1 ] || exit 69

@PROBE_FUNCTION@

phase 'Checking USB capacity and write accessibility'
probe storage_usb df -k "$BASE"
# A small USB write is necessary to establish write accessibility. It never
# falls back to persistent internal storage. All ordinary output streams to USB.
printf 'USB write verified\n' > "$OUT/usb-write-check.txt"
rm -f "$OUT/usb-write-check.txt"
phase 'Inventorying internal storage before comprehensive discovery'
probe storage df -k / /proc/boot /fs/mp /fs/rwdata /fs/images /fs/Nuance /fs/tmpfs
probe storage_mounts mount
# No internal deletion rule is qualified for any physical APIM. The authorized
# housekeeping set is deliberately empty. No logs or personal data are archived.
phase 'Safe housekeeping unavailable — preserving all internal files'
comprehensive=true
# Critical/unknown private RAM capacity blocks comprehensive collection. No
# universal rwdata threshold is asserted for a read-only metadata pass.
inventory_safe "$OUT/probes/storage.txt" || comprehensive=false
probe storage_after df -k / /proc/boot /fs/mp /fs/rwdata /fs/images /fs/Nuance /fs/tmpfs
inventory_safe "$OUT/probes/storage_after.txt" || comprehensive=false
printf '{"schema_version":1,"policy":"metadata-only-0.4","safe_housekeeping_authorized":true,"cleanup":"skipped-unqualified","deleted_files":0,"recovered_bytes":0,"before_after_measured":true,"max_output_bytes":1048576,"max_file_bytes":32768,"max_seconds":180,"usb_reserve_kib":2048,"comprehensive":%s}\n' "$comprehensive" > "$OUT/storage-preflight.json"
phase 'Gathering system information'
probe os uname -s
probe release uname -r
probe version uname -v
probe architecture uname -m
phase 'Gathering hardware information'
probe resources pidin info
probe cpu pidin syspage=cpuinfo
phase 'Discovering vehicle communication interfaces'
probe devices ls -1 /dev
probe ipc ls -1 /dev/name/local
phase 'Investigating native CAN capabilities — names only, no transmission'
probe processes pidin -F %N
phase 'Investigating Bluetooth capabilities — no pairing or adapter commands'
probe boot_executables ls -1 /proc/boot
probe executables ls -1 /bin /usr/bin /sbin /usr/sbin /apps/bin /apps/usr/sbin /fs/mp/apps/usr/sbin
phase 'Checking available diagnostic interfaces'
probe libraries ls -1 /lib /usr/lib /apps/lib /apps/usr/lib /fordhmi/lib /fs/mp/apps/usr/lib /fs/mp/fordhmi/lib
probe homebrew_tools ls -1 /fs/rwdata/dev
phase 'Collecting applicable vehicle information — system metadata only'
probe firmware awk '/^[Vv][Ee][Rr][Ss][Ii][Oo][Nn][ \t]*=[ \t]*[0-9.]+[ \t]*$/ {print} /^SYNCGen3[.]0_[0-9.]+(_PRODUCT)?$/ {print} /^Version Number = SYNCGen3[.]0_[0-9.]+_PRODUCT$/ {print} /^Ford Part Number = [A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9]-14G381-[A-Z0-9]+$/ {print} /^(APIM_PART_NUMBER|APIM_MODEL)=[A-Z0-9]+-14G371-[A-Z0-9]+$/ {print} /^(CIP_VERSION|VIP_VERSION)=[0-9.]+$/ {print}' /fs/mp/Version.inf
# Version marker names and image names only. Never read package contents, logs,
# databases, device nodes or user configuration. Unknown paths yield limitations.
probe installed_packages ls -1 /fs/rwdata/.Version
probe package_images ls -1 /fs/images
# A fixed sixty-four-byte executable header is metadata, not a binary image dump.
# It establishes ELF class/endian/machine only, not complete QNX/ARM ABI parity.
probe executable_abi od -An -t x1 -N64 /proc/boot/procnto
probe graphics ls -1 /usr/lib/graphics /usr/photon /dev/screen
probe integration ls -d /fs/mp/fordhmi/qml/hmicustomapps /fs/mp/fordhmi/qml/hmicustomapps/apps.json /fs/mp/scripts/startup_gf.sh
phase 'Checking installed homebrew prerequisites'
probe prerequisites awk '/^(FMODS_TOOLS|FMODS_INSTALLER|CUSTOM_APPS_LOADER)_[0-9.]+$/ {print}' /fs/rwdata/dev/mods_tools.txt /fs/mp/etc/installed_mods.txt
check_budget || exit 74
printf '' > "$OUT/capabilities.tsv"
for utility in bluetooth btconfig io-bluetooth io-bt btspp rfcomm sdptool hcitool io-pkt-v4-hc io-net curl wget openssl nslookup host ping usb nicinfo dev-can canctl screen qcc ldd readelf use utserviceutility instutility; do
    if command -v "$utility" >/dev/null 2>&1; then available=true; else available=false; fi
    printf '%s\t%s\n' "$utility" "$available" >> "$OUT/capabilities.tsv"
done
phase 'Writing results to USB'
read collection < "$BASE/collection.id"
read package < "$BASE/package.id"
read profile < "$BASE/profile.id"
for id in "$collection" "$package" "$profile"; do
    case "$id" in ''|*[!a-f0-9-]*) exit 64 ;; esac
    [ "${#id}" -eq 36 ] || exit 64
done
# This first pass intentionally leaves active interfaces unqualified.
outcome=partial
[ "$method" != unavailable ] || outcome=failed
if [ "$method" = instutility ] && ! kill -0 "$gui" 2>/dev/null; then
    outcome=failed
fi
for required in os release architecture; do
    awk -F '\t' -v name="$required" '$1 == name && $2 == 0 {ok=1} END {exit !ok}' "$OUT/index.tsv" || outcome=failed
done
printf '%s\n' 'Metadata presence is not a diagnostic capability qualification. No CAN or adapter requests were sent.' 'Bluetooth pairing, SPP/RFCOMM, vehicle routing, HTTPS/TLS and native graphics still need separate qualification.' 'Internal cleanup skipped: no platform-qualified disposable files. No logs, dumps or private databases copied.' 'Internal storage thresholds remain platform qualification gated; metadata is read-only.' 'Package markers do not prove mounted software versions. APIM configuration remains uncollected; no private stores are read.' 'Screen feedback uses documented FMods interfaces and has not been hardware validated on this APIM.' > "$OUT/limitations.txt"
check_budget || exit 74
phase 'Verifying collected results'
printf '{"schema_version":2,"package_version":"0.5.1","kind":"system-metadata","run_id":"run-001","collection_id":"%s","package_id":"%s","profile_id":"%s","vehicle_requests":0,"persistent_changes":false,"hardware_validated":false,"integrity":"posix-cksum","completion":"%s","feedback":"%s"}\n' "$collection" "$package" "$profile" "$outcome" "$method" > "$OUT/manifest.json"
phase 'Finalizing collection'
# No collector child or watchdog may remain when files are frozen.
phase 'Stopping background collection processes'
cleanup
stop_deadline
stop_gui
wait
phase 'Collection finalized — notification waits for USB launcher exit'
printf '{"schema_version":2,"collection_id":"%s","outcome":"%s","required_probes":24,"finished_probes":24,"background_collection_finished":true,"integrity_required":true,"flush_required":true,"notification_gate":"launcher-and-collector-exit","hardware_validated":false}\n' "$collection" "$outcome" > "$OUT/completion.json"
(
    cd "$OUT"
    cksum manifest.json completion.json storage-preflight.json index.tsv capabilities.tsv limitations.txt STARTED.txt status.tsv probes/*.txt > CHECKSUMS.cksum
)
while read crc bytes path; do
    set -- $(cksum "$OUT/$path")
    [ "$1" = "$crc" ] && [ "$2" = "$bytes" ] || exit 74
done < "$OUT/CHECKSUMS.cksum"
printf 'SyncScan collection finalized. See completion.json for outcome.\n' > "$OUT/COMPLETE.txt.tmp"
mv "$OUT/COMPLETE.txt.tmp" "$OUT/COMPLETE.txt"
sync
# No USB reads/writes after this point. Notify from RAM after both shells exit.
trap - 0
notify_finish "$outcome"
exit 0
