/* SPDX-License-Identifier: GPL-2.0-or-later
 * Independent OMAP4/5 HSMMC single-block PIO subset, reusing QEMU eMMC card.
 * Register facts: Linux omap_hsmmc.c / omap5-l4.dtsi (base +0x100).
 * No DMA, multi-block, erase, tuning or security success stubs.
 */
#include "qemu/osdep.h"
#include "hw/sysbus.h"
#include "hw/irq.h"
#include "hw/sd/sd.h"
#include "qemu/bswap.h"
#include "qemu/log.h"
#include "qom/object.h"
#define TYPE_SS_MMC "syncscan-omap5-hsmmc"
OBJECT_DECLARE_SIMPLE_TYPE(SSMMC,SS_MMC)
struct SSMMC{SysBusDevice parent;MemoryRegion mmio;SDBus bus;qemu_irq irq;uint32_t arg,cmd,blk,stat,ie,ise,hctl,sysctl,rsp[4];unsigned remaining;bool writing;};
static void mmc_irq(SSMMC *s){qemu_set_irq(s->irq,!!(s->stat&s->ie&s->ise));}
static void mmc_reset(DeviceState *d){SSMMC *s=SS_MMC(d);s->arg=s->cmd=s->stat=s->ie=s->ise=s->hctl=s->sysctl=s->remaining=0;s->writing=false;s->blk=512;memset(s->rsp,0,sizeof(s->rsp));mmc_irq(s);}
static void mmc_error(SSMMC *s,const char *reason){s->stat|=(1u<<15)|(1u<<16);qemu_log_mask(LOG_UNIMP,"SS_MMIO_UNSUPPORTED hsmmc %s\n",reason);mmc_irq(s);}
static void mmc_command(SSMMC *s){SDRequest r={.cmd=s->cmd>>24,.arg=s->arg,.crc=0};uint8_t response[16];size_t n;bool supported;
 supported=r.cmd==0||r.cmd==1||r.cmd==2||r.cmd==3||r.cmd==7||r.cmd==8||r.cmd==9||r.cmd==13||r.cmd==16||r.cmd==17||r.cmd==24;
 if(!supported||(s->cmd&1)||s->remaining){mmc_error(s,"command/DMA refused");return;}
 if(!(s->hctl&(1u<<8))||(s->sysctl&7)!=7){mmc_error(s,"clock/power unavailable");return;}
 if((r.cmd==17||r.cmd==8||r.cmd==24)&&((s->blk&0xffff)!=512||(s->blk>>16)>1)){mmc_error(s,"block size/count");return;}
 n=sdbus_do_command(&s->bus,&r,response,sizeof(response));memset(s->rsp,0,sizeof(s->rsp));
 if((s->cmd&(3u<<16)) && !n){mmc_error(s,"card response missing");return;}
 if(n==4)s->rsp[0]=ldl_be_p(response);
 else if(n==16){unsigned i;for(i=0;i<4;i++)s->rsp[i]=ldl_be_p(response+12-i*4);}
 if(r.cmd==17||r.cmd==8){if(!sdbus_data_ready(&s->bus)){mmc_error(s,"card data not ready");return;}s->remaining=512;s->writing=false;s->stat|=1u<<5;}
 if(r.cmd==24){if(!sdbus_receive_ready(&s->bus)){mmc_error(s,"card write not ready");return;}s->remaining=512;s->writing=true;s->stat|=1u<<4;}
 s->stat|=1;mmc_irq(s);
}
static uint64_t mmc_read(void *p,hwaddr a,unsigned size){SSMMC *s=p;switch(a){
 case 0x10:return 0;case 0x114:return 1;
 case 0x204:return s->blk;case 0x208:return s->arg;case 0x20c:return s->cmd;
 case 0x210:case 0x214:case 0x218:case 0x21c:return s->rsp[(a-0x210)/4];
 case 0x220:{uint32_t v=0;unsigned i;if(s->writing||s->remaining<4){mmc_error(s,"empty data read");return 0;}for(i=0;i<4;i++)v|=(uint32_t)sdbus_read_byte(&s->bus)<<(i*8);s->remaining-=4;if(!s->remaining){s->stat&=~(1u<<5);s->stat|=2;mmc_irq(s);}return v;}
 case 0x224:return (sdbus_get_inserted(&s->bus)?1u<<16:0)|(s->remaining?1u<<(s->writing?10:11):0);
 case 0x228:return s->hctl;case 0x22c:return s->sysctl;case 0x230:return s->stat;case 0x234:return s->ie;case 0x238:return s->ise;
 default:qemu_log_mask(LOG_UNIMP,"SS_MMIO_UNSUPPORTED hsmmc read 0x%" HWADDR_PRIx "\n",a);return 0;}}
static void mmc_write(void *p,hwaddr a,uint64_t value,unsigned size){SSMMC *s=p;uint32_t v=value;switch(a){
 case 0x10:if(v&1)mmc_reset(DEVICE(s));return;
 case 0x204:s->blk=v;return;case 0x208:s->arg=v;return;case 0x20c:s->cmd=v;mmc_command(s);return;
 case 0x220:{unsigned i;if(!s->writing||s->remaining<4){mmc_error(s,"unexpected data write");return;}for(i=0;i<4;i++)sdbus_write_byte(&s->bus,v>>(i*8));s->remaining-=4;if(!s->remaining){s->writing=false;s->stat&=~(1u<<4);s->stat|=2;mmc_irq(s);}return;}
 case 0x228:if((v&(1u<<8))&&(v&0xe00)!=0xe00){mmc_error(s,"unsupported voltage");return;}s->hctl=v;if(v&(1u<<8))sdbus_set_voltage(&s->bus,3300);return;
 case 0x22c:if(v&(7u<<24)){mmc_reset(DEVICE(s));return;}s->sysctl=v;if(v&1)s->sysctl|=2;else s->sysctl&=~2u;return;
 case 0x230:s->stat&=~v;mmc_irq(s);return;case 0x234:s->ie=v;mmc_irq(s);return;case 0x238:s->ise=v;mmc_irq(s);return;
 default:mmc_error(s,"unsupported register write");}}
static const MemoryRegionOps mmc_ops={.read=mmc_read,.write=mmc_write,.endianness=DEVICE_LITTLE_ENDIAN,.valid.min_access_size=4,.valid.max_access_size=4,.impl.min_access_size=4,.impl.max_access_size=4};
static void mmc_init(Object *o){SSMMC *s=SS_MMC(o);memory_region_init_io(&s->mmio,o,&mmc_ops,s,TYPE_SS_MMC,0x1000);sysbus_init_mmio(SYS_BUS_DEVICE(o),&s->mmio);sysbus_init_irq(SYS_BUS_DEVICE(o),&s->irq);qbus_init(&s->bus,sizeof(s->bus),TYPE_SD_BUS,DEVICE(o),"syncscan-emmc");}
static const VMStateDescription mmc_vmstate={.name=TYPE_SS_MMC,.unmigratable=true};
static void mmc_class(ObjectClass *oc,const void *data){DeviceClass *dc=DEVICE_CLASS(oc);device_class_set_legacy_reset(dc,mmc_reset);dc->vmsd=&mmc_vmstate;}
static const TypeInfo mmc_type={.name=TYPE_SS_MMC,.parent=TYPE_SYS_BUS_DEVICE,.instance_size=sizeof(SSMMC),.instance_init=mmc_init,.class_init=mmc_class};
static void mmc_register(void){type_register_static(&mmc_type);}type_init(mmc_register)
