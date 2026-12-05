/* Own caller of empty PPS client lifetime only. No service/parse/encode claim. */
extern void pps_encoder_initialize(void *,int),pps_encoder_cleanup(void *),pps_encoder_reset(void *),pps_decoder_cleanup(void *);
extern int pps_decoder_initialize(void *,char *),pps_encoder_length(void *),ss_compat_heap_statistics(unsigned *,unsigned),puts(const char *);
extern const char *pps_encoder_buffer(void *);
int main(void){unsigned e[16],d[16],before[12],after[12],i,j,previous=0;
 for(j=0;j<16;j++)e[j]=d[j]=0x5a5a5a5a;
#ifndef SS_PPS_CASE
 if(ss_compat_heap_statistics(before,12))return 1;
 for(i=0;i<128;i++){pps_encoder_initialize(e,i&1);if(e[0]==previous||!e[0]||pps_decoder_initialize(d,0))return 2;previous=e[0];
  if(pps_encoder_length(e)||!pps_encoder_buffer(e)||*pps_encoder_buffer(e))return 3;pps_encoder_reset(e);
  if(pps_encoder_length(e)||*pps_encoder_buffer(e))return 4;
  for(j=1;j<16;j++)if(e[j]!=0x5a5a5a5a||d[j]!=0x5a5a5a5a)return 5;
  pps_encoder_cleanup(e);pps_decoder_cleanup(d);if(e[0]||d[0])return 6;
 }
 if(ss_compat_heap_statistics(after,12)||before[0]!=after[0]||before[3]!=after[3])return 7;
 puts("SS_ARM_EMPTY_PPS_CLIENT_GENERATION_BUFFER_RESET_LIFETIME_RECLAIM_PASS");return 0;
#else
#if SS_PPS_CASE == 1
 pps_encoder_initialize(e,0);pps_encoder_cleanup(e);pps_encoder_cleanup(e);
#elif SS_PPS_CASE == 2
 (void)pps_decoder_initialize(d,"not-a-supported-parser");
#elif SS_PPS_CASE == 3
 pps_encoder_initialize((void *)0x60000000,0);
#elif SS_PPS_CASE == 4
 pps_encoder_initialize(e,0);pps_decoder_cleanup(e);
#else
 pps_encoder_initialize(e,0);pps_encoder_initialize(e,0);
#endif
 return 99;
#endif
}
