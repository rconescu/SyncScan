#ifndef SYNCSCAN_SAFETY_H
#define SYNCSCAN_SAFETY_H
/* Version 0.1 has no live execution implementation. No field can enable it. */
enum ss_mode { SS_DISCONNECTED=0, SS_SIMULATED=1, SS_LIVE_READ_ONLY=2, SS_LIVE_QUALIFIED=3 };
enum ss_operation { SS_READ=0, SS_CONFIG=1, SS_SERVICE=2, SS_CLEAR_DTC=3, SS_FIRMWARE=4 };
enum ss_guard {
    SS_OK=0, SS_NOT_CONNECTED, SS_UNQUALIFIED, SS_AUTHORIZATION,
    SS_IDENTITY, SS_APPLICABILITY, SS_VOLTAGE, SS_STATIONARY,
    SS_IGNITION, SS_BACKUP, SS_UNSTABLE, SS_UNSUPPORTED, SS_MOTION_LOCKED, SS_STORAGE_BLOCKED
};
int ss_safety_check(int mode, int operation, int authorized, int identity,
                    int firmware_matches, double voltage, int stationary,
                    int ignition_on, int backup_verified, int stable);
const char *ss_guard_message(int result);
#endif
