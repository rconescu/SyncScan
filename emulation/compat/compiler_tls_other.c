/* Same compiler TLS object accessed from a separately compiled translation unit. */
extern __thread volatile unsigned initialized;
int ss_tls_other(void){unsigned value=initialized;initialized++;return initialized==value+1?0:1;}
