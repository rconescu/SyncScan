# Sourced by the authorized USB entry point only. Metadata-only refusal report.
# There is currently NO qualified Installer version/liveness contract. Never
# turn a marker file, parent shell, root UID, or process name into execution
# authority. This gate intentionally stops before RAM staging/collection.
umask 077
# Capacity is established before even the small refusal report is created.
for needed in sleep head kill awk cksum sync; do command -v "$needed" >/dev/null 2>&1 || exit 69; done
bootstrap_metadata df -k "$BASE" | awk -v origin="${BASE%/SyncMyMod}" '$NF == origin && $4 ~ /^[0-9]+$/ && $4 >= 2048 {space=1} $1 == "SYNCSCAN_BOOT_EXIT" && $2 == 0 {done=1} END {exit !(space && done)}' || exit 74
pre_out="$BASE/SyncScan-results"
[ ! -L "$pre_out" ] || exit 73
[ ! -e "$pre_out/run-001" ] || exit 78
mkdir -p "$pre_out/run-001" || exit 74
pre_out="$pre_out/run-001"
printf '%s\n' 'SyncScan prerequisite validation started.' > "$pre_out/STARTED.txt" || exit 74
# Each observation is time/output bounded. No arguments, environment, general
# logs, phone data, user databases, filesystems or device nodes are enumerated.
for needed in sleep head kill awk cksum sync; do
    command -v "$needed" >/dev/null 2>&1 || {
        printf '%s\n' 'Required bounded-report utilities unavailable; collection refused.' > "$pre_out/FAILED.txt"
        exit 69
    }
done
{
    printf 'system\n'; bootstrap_metadata uname -s
    printf 'release\n'; bootstrap_metadata uname -r
    printf 'architecture\n'; bootstrap_metadata uname -m
    printf 'effective_uid\n'; bootstrap_metadata id -u
    printf 'tools_version_marker_not_execution_proof\n'
    if [ -f /fs/rwdata/dev/mods_tools.txt ] && [ ! -L /fs/rwdata/dev/mods_tools.txt ]; then
        bootstrap_metadata awk '/^(FMODS_TOOLS|MODS_TOOLS)_[0-9]+([.][0-9]+)*$/ {print}' /fs/rwdata/dev/mods_tools.txt
    else printf 'version marker unavailable\n'; fi
    printf 'installer_marker_not_liveness_proof\n'
    if [ -f /fs/mp/etc/installed_mods.txt ] && [ ! -L /fs/mp/etc/installed_mods.txt ]; then
        bootstrap_metadata awk '/^[A-Z_]*(DAEMON|INSTALLER)_[0-9]+([.][0-9]+)*$/ {print}' /fs/mp/etc/installed_mods.txt
    else printf 'installer marker unavailable\n'; fi
    printf 'installer_reference_v1_file_checksum_not_liveness_proof\n'
    if [ -f /fs/mp/scripts/usb_installer.sh ] && [ ! -L /fs/mp/scripts/usb_installer.sh ]; then
        bootstrap_metadata cksum /fs/mp/scripts/usb_installer.sh
    else printf 'installer script unavailable\n'; fi
    printf 'installer_parent_script_descriptor_only\n'
    case "${PPID:-}" in
        ''|*[!0-9]*) printf 'parent identity unavailable\n' ;;
        *)
            # QNX documents %o as descriptor metadata, not arguments or environment.
            # Filter before writing to USB; no unrelated descriptor names survive.
            bootstrap_metadata pidin -p "$PPID" -F '%o' | awk '$NF == "/fs/mp/scripts/usb_installer.sh" || $NF == "fs/mp/scripts/usb_installer.sh" {observed=1} $1 == "SYNCSCAN_BOOT_EXIT" && $2 == 0 {finished=1} END {if (finished && observed) print "reference_script_descriptor observed; host-completion unqualified"; else print "reference_script_descriptor unverified"}'
        ;;
    esac
    printf 'required_utility_availability\n'
    for needed in sh cp df awk head ls mkdir sync sleep kill cksum mv date cat pidin instutility utserviceutility; do
        if command -v "$needed" >/dev/null 2>&1; then printf '%s available\n' "$needed"; else printf '%s unavailable\n' "$needed"; fi
    done
    printf 'usb_capacity\n'; bootstrap_metadata df -k "$BASE"
} > "$pre_out/prerequisites.txt" || exit 74
# Fixed, bounded machine-readable policy result; observations are untrusted data.
printf '{"schema_version":1,"kind":"syncscan-prerequisite-refusal","package_version":"0.5.2","collection_id":"%s","package_id":"%s","profile_id":"%s","result":"refused","reason":"No qualified FMods Installer version and operational-liveness contract is available. Marker files and jailbreak possession are insufficient.","comprehensive_collection_started":false,"vehicle_requests":0,"persistent_changes":false,"safe_removal_confirmed":false}\n' "$collection" "$package" "$profile" > "$pre_out/prerequisite.json" || exit 74
printf '%s\n' 'SyncScan Discovery Not Started — Prerequisites Unverified' 'No comprehensive collection, internal cleanup or vehicle request occurred.' 'Installer operation/version and homebrew compatibility are not qualified.' 'Leave the USB connected, shut the parked vehicle down normally, open the driver door and let SYNC shut down fully before retrieving USB.' 'Return USB to Manager. Do not repeat or install/repair homebrew automatically.' > "$pre_out/FAILED.txt" || exit 74
(cd "$pre_out"; cksum STARTED.txt prerequisites.txt prerequisite.json FAILED.txt > CHECKSUMS.cksum) || exit 74
# Do not invoke unknown native tools or write the status surface until its
# prerequisites are qualified. This refusal deliberately makes no GUI/safe-
# removal promise. A missing Installer means even this entry may never execute.
bootstrap_metadata sync | awk '$1 == "SYNCSCAN_BOOT_EXIT" && $2 == 0 {done=1} END {exit !done}' || exit 74
exit 78
