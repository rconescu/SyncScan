/* Independent standard-EHCI board wrapper and narrow QEMU tablet client.
 * Reuses reviewed MIT TinyUSB host/EHCI/HID implementation. Polling only,
 * single execution context, architectural CPU data cache must be disabled.
 * No physical USB access, no FMods/installation/security success claims. */
#include "tusb.h"
#include "host/hcd.h"
#include "portable/ehci/ehci_api.h"
extern unsigned long long ss_compat_milliseconds(void);
extern unsigned delay(unsigned);
extern void ss_usb_evidence(const char *);
static bool polling;
static unsigned attached,started,overflow;
static unsigned observed_press,observed_release;
void ss_usb_trace(unsigned stage,unsigned value){static unsigned count;char line[96];if(count++>=24)return;snprintf(line,sizeof(line),"SS_USB_TRACE stage=%u value=%u\n",stage,value);ss_usb_evidence(line);}
int ss_usb_press_release_seen(void){return attached&&observed_press&&observed_release;}
struct sample {int x,y,buttons,wheel;};
static struct sample queue[32];static unsigned head,tail;
static void registers(const char *phase){char s[160];volatile uint32_t *op=(volatile uint32_t *)0x4a064c10;
 snprintf(s,sizeof(s),"SS_USB_%s cmd=%08x status=%08x port=%08x config=%08x\n",phase,op[0],op[1],op[0x44/4],op[0x40/4]);ss_usb_evidence(s);}
void ss_usb_dump(void){registers("TRANSFER_FAILURE");
#if CFG_TUH_HUB
 extern void ss_ehci_dump(void);ss_ehci_dump();
#endif
}
uint32_t tusb_time_millis_api(void){return (uint32_t)ss_compat_milliseconds();}
void tusb_time_delay_ms_api(uint32_t ms){while(ms){unsigned n=ms>1000?1000:ms;delay(n);ms-=n;}}
bool hcd_init(uint8_t port,const tusb_rhport_init_t *init){
 volatile uint32_t *op=(volatile uint32_t *)0x4a064c10;uint32_t sctlr;uint32_t deadline=tusb_time_millis_api()+100;
 (void)init;if(port)return false;
 __asm__ volatile("mrc p15,0,%0,c1,c0,0":"=r"(sctlr));
 if(sctlr&4){ss_usb_evidence("SS_USB_REFUSE_CACHE_ENABLED\n");return false;}
 op[0]=2;while(op[0]&2)if((int32_t)(tusb_time_millis_api()-deadline)>=0)return false;
 /* Standard EHCI routing to this host; no companion controller supported. */
 op[0x40/4]=1;
 {bool ok=ehci_init(port,0x4a064c00,0x4a064c10);registers("EHCI_INITIALIZED");return ok;}
}
void hcd_int_enable(uint8_t p){if(!p)polling=true;}
void hcd_int_disable(uint8_t p){if(!p)polling=false;}
static bool coherent(void){uint32_t v;__asm__ volatile("mrc p15,0,%0,c1,c0,0;dsb sy":"=r"(v)::"memory");return !(v&4);}
bool hcd_dcache_clean(const void *p,uint32_t n){(void)p;(void)n;return coherent();}
bool hcd_dcache_invalidate(const void *p,uint32_t n){(void)p;(void)n;return coherent();}
bool hcd_dcache_clean_invalidate(const void *p,uint32_t n){(void)p;(void)n;return coherent();}
void tuh_hid_mount_cb(uint8_t address,uint8_t instance,const uint8_t *descriptor,uint16_t length){
 uint16_t vendor,product;uint32_t hash=2166136261u;unsigned i;
 for(i=0;i<length;i++)hash=(hash^descriptor[i])*16777619u;
 /* Hash is a model-format discriminator, not authentication. */
 if(!tuh_vid_pid_get(address,&vendor,&product)||vendor!=0x0627||product!=1||length!=74||hash!=SS_QEMU_TABLET_DESCRIPTOR_FNV){ss_usb_evidence("SS_USB_UNSUPPORTED_HID_DESCRIPTOR\n");return;}
 attached=1;ss_usb_evidence("SS_USB_ACTUAL_TABLET_ENUMERATED\n");
 if(!tuh_hid_receive_report(address,instance))ss_usb_evidence("SS_USB_REPORT_REQUEST_FAILED\n");
}
void tuh_hid_umount_cb(uint8_t a,uint8_t i){(void)a;(void)i;attached=0;head=tail=observed_press=observed_release=0;ss_usb_evidence("SS_USB_TABLET_REMOVED\n");}
void tuh_hid_report_received_cb(uint8_t a,uint8_t i,const uint8_t *r,uint16_t n){
 if(attached&&n==6){unsigned x=r[1]|r[2]<<8,y=r[3]|r[4]<<8;
  if(x<=32767&&y<=32767&&!(r[0]&0xe0)){
   if(r[0]&1)observed_press=1;else if(observed_press)observed_release=1;
   unsigned next=(head+1)%32;if(next==tail){overflow=1;ss_usb_evidence("SS_USB_INPUT_OVERFLOW\n");}
   else {queue[head]=(struct sample){(int)((x*799u+16383)/32767),(int)((y*479u+16383)/32767),(r[0]&31),(int)(int8_t)r[5]};head=next;}
  }else ss_usb_evidence("SS_USB_INVALID_TABLET_REPORT\n");
 }else ss_usb_evidence("SS_USB_INVALID_TABLET_REPORT_LENGTH\n");
 if(attached&&!overflow&&!tuh_hid_receive_report(a,i))ss_usb_evidence("SS_USB_REPORT_REQUEST_FAILED\n");
}
int ss_usb_poll(void){
 if(!started){tusb_rhport_init_t init={.role=TUSB_ROLE_HOST,.speed=TUSB_SPEED_HIGH};started=1;if(!tusb_init(0,&init)){ss_usb_evidence("SS_USB_INITIALIZATION_FAILED\n");return -1;}}
 if(polling){static unsigned polls;
  if(!polls)ss_usb_evidence("SS_USB_FIRST_HCD_POLL\n");hcd_int_handler(0,false);
  if(!polls)ss_usb_evidence("SS_USB_FIRST_HOST_TASK\n");tuh_task_ext(0,false);
  if(!polls)ss_usb_evidence("SS_USB_FIRST_HOST_TASK_RETURNED\n");
  if(++polls==100||polls==500)registers("POLL");}
 return overflow?-1:0;
}
int ss_usb_next_pointer_details(int *x,int *y,int *buttons,int *wheel){
 if(ss_usb_poll()<0)return -1;if(head==tail)return 0;
 *x=queue[tail].x;*y=queue[tail].y;*buttons=queue[tail].buttons;*wheel=queue[tail].wheel;tail=(tail+1)%32;return 1;
}

/* Preserve the already qualified left-button-only caller contract. */
int ss_usb_next_pointer(int *x,int *y,int *buttons){int wheel,result=ss_usb_next_pointer_details(x,y,buttons,&wheel);if(result>0)*buttons&=1;return result;}
