#ifndef SYNCSCAN_SECURITY_H
#define SYNCSCAN_SECURITY_H
#include <stdint.h>
#include <stddef.h>
enum ss_security_class { SS_SEC_UNKNOWN, SS_SEC_READ_ONLY, SS_SEC_CONVENIENCE,
    SS_SEC_INFOTAINMENT, SS_SEC_STORAGE, SS_SEC_INSTALLATION, SS_SEC_SERVICE,
    SS_SEC_AUTHORIZED_KEY_PROGRAMMING,
    SS_SEC_IMMOBILIZER_BYPASS=10, SS_SEC_UNAUTHORIZED_KEY, SS_SEC_AUTH_BYPASS,
    SS_SEC_ANTITHEFT_DEFEAT, SS_SEC_ODOMETER, SS_SEC_SAFETY_DEFEAT,
    SS_SEC_EMISSIONS_DEFEAT, SS_SEC_PROTECTED_SECURITY };
/* Classification validation is never dispatch authority. Imported data cannot
 * add an executor. Physical consequential execution remains unavailable. */
int ss_security_class_check(int classification, int mutation, int qualified);
int ss_security_operation(const char *operation_id, int mode);
int ss_security_feature(const char *feature_id);
/* Pure bitwise planning; these functions never transmit or write configuration. */
int ss_masked_field(uint64_t current, uint64_t mask, uint64_t value, unsigned bits, uint64_t *out);
int ss_masked_combination(const uint64_t *current, const uint64_t *masks,
    const uint64_t *values, const unsigned *bits, size_t count, uint64_t *out);
#endif
