#ifndef SYNCSCAN_NATIVE_JOURNAL_H
#define SYNCSCAN_NATIVE_JOURNAL_H
#include "syncscan/application.h"
#define SS_NATIVE_RECORD_BYTES 512u
#define SS_NATIVE_RECORD_LIMIT 128u
/* Owned POSIX adapter for the production journal callback. Physical mode never
 * gains an executor from opening a file. No background workers or device I/O. */
typedef struct {
 int directory,lock,healthy,pending,has_last,undoing;
 unsigned sequence,records,last_kind,last_mask;
 int last_before[SS_MAX_CONFIG],last_after[SS_MAX_CONFIG];
 char profile[64],definitions[65];
} ss_native_journal;
int ss_native_journal_open(ss_native_journal *,const char *,ss_app *);
void ss_native_journal_close(ss_native_journal *);
int ss_native_journal_sink(void *,int,const int *,const int *,size_t,unsigned,unsigned);
int ss_native_backup(ss_native_journal *,ss_app *);
int ss_native_undo(ss_native_journal *,ss_app *);
int ss_native_reconcile(ss_native_journal *,ss_app *);
#endif
