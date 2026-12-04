#ifndef SYNCSCAN_APPLICATION_H
#define SYNCSCAN_APPLICATION_H
#include "syncscan/transport.h"
#include "syncscan/assurance.h"
#include "syncscan/protocol.h"
#include <stdint.h>

/* Shared production state and dispatch. A physical mode never links a vehicle
 * provider in this release. Simulation is explicit and cannot qualify hardware. */
#define SS_APP_ABI 2
#define SS_MAX_MODULES 16
#define SS_MAX_PIDS 16
#define SS_MAX_CONFIG 16
#define SS_RECORDS 64
typedef struct { const char *id, *name, *network; unsigned address; int network_index; } ss_module_def;
typedef struct { const char *id, *name, *manufacturer, *family; int year; unsigned modules, pids, config; } ss_profile_def;
typedef struct { const char *id, *title, *unit; unsigned pid; size_t module; } ss_pid_def;
typedef struct { const char *id; int kind, minimum, maximum, initial; } ss_config_def;
typedef struct { size_t module; uint8_t high, low; const char *description; } ss_dtc_def;
typedef struct {
    const ss_profile_def *profiles; size_t profiles_count;
    const ss_module_def *modules; size_t modules_count;
    const ss_pid_def *pids; size_t pids_count;
    const ss_config_def *config; size_t config_count;
    const ss_dtc_def *dtcs; size_t dtcs_count;
    const char *revision;
} ss_catalog;
extern const ss_catalog ss_definitions;
enum ss_menu { SS_HOME, SS_CONFIGURATION, SS_SERVICES, SS_DIAGNOSTICS, SS_GAUGES, SS_RADIO_ENHANCEMENTS, SS_MENU_COUNT };
enum ss_scenario { SS_PARKED, SS_DRIVING, SS_LOW_VOLTAGE, SS_IGNITION_OFF, SS_DISCONNECT,
    SS_TIMEOUT, SS_MALFORMED, SS_INTERRUPTED_WRITE, SS_READBACK_MISMATCH, SS_REVERSE, SS_UNKNOWN_GEAR, SS_STALE_GEAR, SS_CONTRADICTORY_GEAR, SS_FACTORY_CALL, SS_SCENARIO_COUNT };
enum ss_tx_state { SS_TX_IDLE, SS_TX_PREPARED, SS_TX_VERIFIED, SS_TX_UNKNOWN, SS_TX_MISMATCH };
enum ss_compatibility { SS_COMPAT_UNSUPPORTED, SS_COMPAT_UNTESTED, SS_COMPAT_PARTIAL, SS_COMPAT_SUPPORTED };
enum ss_capability { SS_CAP_GRAPHICS=1, SS_CAP_TOUCH=2, SS_CAP_NATIVE_RX=4,
    SS_CAP_NATIVE_DIAGNOSTICS=8, SS_CAP_MX_SPP=16, SS_CAP_STORAGE=32, SS_CAP_TLS=64 };
typedef struct {
    const char *os, *release, *architecture, *graphics_adapter;
    unsigned observed, qualified;
    int simulation;
} ss_environment;
typedef struct { int status; unsigned missing, unqualified; } ss_compatibility_result;
int ss_compatibility_check(const ss_environment *, unsigned required, ss_compatibility_result *);
const char *ss_compatibility_name(int status);
const char *ss_menu_name(int menu);
const char *ss_scenario_name(int scenario);
typedef struct ss_app ss_app;
ss_app *ss_app_create(int mode, const char *profile_id);
ss_app *ss_app_create_apim(int mode);
int ss_app_environment(ss_app *, int homebrew);
int ss_app_homebrew_check(ss_app *);
void ss_app_destroy(ss_app *);
int ss_app_select_profile(ss_app *, const char *profile_id);
int ss_app_scenario(ss_app *, int scenario);
int ss_app_step(ss_app *, unsigned count);
int ss_app_reset_timeline(ss_app *);
int ss_app_navigate(ss_app *, int menu);
int ss_app_restore(ss_app *, const int *values, size_t count, unsigned revision, int blocked);
int ss_app_backup(ss_app *);
/* Changed-value bit mask; all values validated against selected definitions. */
uint64_t ss_app_prepare(ss_app *, unsigned mask, const int *values, size_t count, int archived_backup_verified);
typedef int (*ss_journal_sink)(void *, int stage, const int *before, const int *intended, size_t count, unsigned mask, unsigned revision);
void ss_app_journal(ss_app *, ss_journal_sink, void *context);
int ss_app_commit(ss_app *, uint64_t token, int authorized);
int ss_app_reconcile(ss_app *);
/* Only a named synthetic procedure is executable. No real service name maps to it. */
int ss_app_start_service(ss_app *, const char *procedure, int authorized);
/* Sanitized sensor responses only; replay cannot carry requests, VIN or routines. */
int ss_app_receive(ss_app *, int network, unsigned source, const uint8_t *, size_t, uint64_t time_ms);
/* No live signal provider is qualified. Setters are fixture-only, rejected in physical mode. */
int ss_app_motion(ss_app *, const ss_motion *);
int ss_app_check_operation(ss_app *, int activity);
int ss_app_storage_available(ss_app *, uint64_t available);
/* Replay observed capacities through the same policy; never enables live mode
 * or qualifies the authored simulation reserves/writability for a real radio. */
int ss_app_storage_model(ss_app *, uint64_t total, uint64_t available);
int ss_app_warning(ss_app *, unsigned id, unsigned priority, int active);
int ss_app_dismiss_warning(ss_app *, unsigned id);
int ss_app_audio_hardware(ss_app *, int bands);
int ss_app_audio_apply(ss_app *, int source, const double *, const double *, const double *, size_t, double);
int ss_app_last_error(const ss_app *);
int ss_app_surface(const ss_app *);
size_t ss_app_snapshot(const ss_app *, char *json, size_t capacity);
size_t ss_app_size(void);
/* Read-only native presentation data. Never supplies credentials, VIN or a live
 * transport. Unavailable telemetry stays invalid rather than being zero-filled. */
typedef struct {
    int simulated, apim_only, menu, scenario, fresh_park, surface, blocked;
    int transaction, service_phase, service_result, gear, factory_priority;
    unsigned tick, revision, config_mask, pid_mask, valid_pids;
    const char *profile_id, *profile_name;
    size_t module_count, dtc_count, config_count, pid_count;
    int config_values[SS_MAX_CONFIG];
    double pid_values[SS_MAX_PIDS];
    ss_partition storage;
} ss_app_view;
int ss_app_read_view(const ss_app *, ss_app_view *);
/* Raw block syntax/byte comparison shared with the host XML boundary. */
int ss_asbuilt_block_valid(const char *label, const char *hex);
int ss_asbuilt_block_compare(const char *left, const char *right);
#endif
