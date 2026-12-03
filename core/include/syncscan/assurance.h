#ifndef SYNCSCAN_ASSURANCE_H
#define SYNCSCAN_ASSURANCE_H
#include <stdint.h>
#include <stddef.h>
/* All policies are production code. Platform qualification and trusted signal
 * provenance are separate requirements; a fixture cannot enable live I/O. */
enum ss_gear { SS_GEAR_UNKNOWN, SS_GEAR_PARK, SS_GEAR_DRIVE, SS_GEAR_REVERSE, SS_GEAR_NEUTRAL };
enum ss_activity { SS_PASSIVE_VIEW, SS_CONFIGURATION_EDIT, SS_ACTIVE_DIAGNOSTICS,
    SS_ROUTINE, SS_UNDO, SS_AUDIO_EDIT, SS_STORAGE_EDIT, SS_INSTALL, SS_LAYOUT_EDIT, SS_DEVELOPER };
enum ss_priority { SS_FACTORY_NONE, SS_FACTORY_NAVIGATION, SS_FACTORY_PHONE,
    SS_FACTORY_CLIMATE, SS_FACTORY_PARKING, SS_FACTORY_CAMERA, SS_FACTORY_EMERGENCY };
typedef struct {
    int automatic, gear, integrity, ignition, engine, parking_brake, priority;
    double speed;
    uint64_t observed_ms, now_ms, max_age_ms;
} ss_motion;
/* 0 allowed, otherwise fail-closed reason. No manual-transmission exemption. */
int ss_motion_check(const ss_motion *, int activity);
int ss_motion_surface(const ss_motion *); /* 0 normal, 1 dashboard, 2 factory */
typedef struct {
    uint64_t total, available, minimum_free, recovery_reserve;
    int writable, policy_qualified;
} ss_partition;
typedef struct {
    uint64_t compressed, installed, extraction, existing, rollback, journal, overhead, runtime;
    int external_staging;
} ss_storage_budget;
/* Checked arithmetic. Existing installation already occupies used space;
 * there is no speculative reclaim credit. Reserve is never counted as free. */
int ss_storage_preflight(const ss_partition *, const ss_storage_budget *, uint64_t *peak, uint64_t *remaining);
int ss_cleanup_eligible(int owned_temporary, int qualified, int regular,
    int symlink, int active, int unresolved, int hash_matches);
enum ss_change_state { SS_CHANGE_PREPARING, SS_CHANGE_VALIDATED, SS_CHANGE_AUTHORIZED,
    SS_CHANGE_EXECUTING, SS_CHANGE_VERIFYING, SS_CHANGE_COMPLETED,
    SS_CHANGE_FAILED, SS_CHANGE_INDETERMINATE, SS_CHANGE_RECOVERING, SS_CHANGE_RESTORED, SS_CHANGE_RECONCILED };
int ss_change_transition(int from, int to, int durable, int authorized,
    int storage_ready, int motion_ready, int health_verified);
int ss_undo_eligible(int reversible, int identity_same, int firmware_same,
    int scoped_values_match, int dependencies_match, int already_undone, int unresolved);
typedef struct { int bands, sources, qualified, protection_preserved; double min_gain, max_gain, min_frequency, max_frequency, min_q, max_q; } ss_audio_caps;
int ss_audio_validate(const ss_audio_caps *, int source, const double *frequency,
    const double *gain, const double *q, size_t count, double preamp);
#define SS_WARNING_SLOTS 8
typedef struct { unsigned id, priority; uint64_t time_ms; int active, dismissed, notified; } ss_warning;
typedef struct { ss_warning items[SS_WARNING_SLOTS]; unsigned cursor; uint64_t last_notice; int noticed; unsigned last_priority; } ss_warnings;
/* IDs refer only to validated observed states, never an inferred DTC. */
int ss_warning_observe(ss_warnings *, unsigned id, unsigned priority, int active,
    int trustworthy, uint64_t now_ms);
int ss_warning_dismiss(ss_warnings *, unsigned id); /* no side effects */
#endif
