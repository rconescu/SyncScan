#include "syncscan/safety.h"
#include <math.h>
int ss_safety_check(int mode, int op, int auth, int identity, int firmware,
                    double volts, int stationary, int ignition, int backup, int stable) {
    if (op < SS_READ || op > SS_FIRMWARE) return SS_UNSUPPORTED;
    if (mode == SS_DISCONNECTED) return SS_NOT_CONNECTED;
    if (mode != SS_SIMULATED) return SS_UNQUALIFIED;
    if (op == SS_FIRMWARE) return SS_UNSUPPORTED;
    if (stable != 1) return SS_UNSTABLE;
    if (op == SS_READ) return SS_OK;
    if (auth != 1) return SS_AUTHORIZATION;
    if (identity != 1) return SS_IDENTITY;
    if (firmware != 1) return SS_APPLICABILITY;
    if (!isfinite(volts) || volts < 12.2 || volts > 15.0) return SS_VOLTAGE;
    if (stationary != 1) return SS_STATIONARY;
    if (ignition != 1) return SS_IGNITION;
    if (backup != 1) return SS_BACKUP;
    return SS_OK;
}
const char *ss_guard_message(int code) {
    static const char *const text[] = {"Ready in simulation", "Connect the simulator",
        "Live vehicle transport is not qualified", "Authorize this specific simulated operation",
        "Vehicle and module identity must match", "Firmware applicability must match",
        "Voltage must be known and within 12.2–15.0 V (simulation policy)",
        "Vehicle must be confirmed stationary", "Ignition must be on",
        "Verify a pre-change backup", "Restore a stable connection", "Operation unavailable", "Verified fresh Park, stationary and factory interface priority are required", "Partition storage and recovery budget cannot be satisfied"};
    if (code < 0 || code > SS_STORAGE_BLOCKED) return "Unknown safety result";
    return text[code];
}
