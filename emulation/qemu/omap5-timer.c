/* SPDX-License-Identifier: GPL-2.0-or-later
 * Independently implemented OMAP4/5 DMTIMER v2 counter/overflow subset.
 * Register facts: TI SYS/BIOS OMAP5430 timer table, Linux timer-ti-dm.h.
 * Functional nonposted mode only. No capture/PWM/PRCM success emulation.
 */
#include "qemu/osdep.h"
#include "hw/sysbus.h"
#include "hw/irq.h"
#include "qemu/timer.h"
#include "qemu/log.h"
#include "migration/vmstate.h"
#include "qom/object.h"
#define TYPE_SS_TIMER "syncscan-omap5-timer"
OBJECT_DECLARE_SIMPLE_TYPE(SSTimer, SS_TIMER)
struct SSTimer { SysBusDevice parent; MemoryRegion mmio; qemu_irq irq; QEMUTimer *alarm;
 uint32_t counter,load,control,status,enable,wake; int64_t epoch; };
#define HZ 19200000
static void irq_update(SSTimer *s){qemu_set_irq(s->irq,!!(s->status&s->enable));}
static uint64_t ticks(SSTimer *s){return ((uint64_t)(qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL)-s->epoch)*HZ)/1000000000;}
static uint32_t current(SSTimer *s){return s->counter+((s->control&1)?ticks(s):0);}
static void schedule(SSTimer *s){timer_del(s->alarm);if(s->control&1)timer_mod(s->alarm,s->epoch+(((UINT64_C(1)<<32)-s->counter)*1000000000+HZ-1)/HZ);}
static void expired(void *opaque){SSTimer *s=opaque;s->status|=2;s->counter=(s->control&2)?s->load:0;s->epoch=qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL);if(!(s->control&2))s->control&=~1u;schedule(s);irq_update(s);}
static void reset(DeviceState *dev){SSTimer *s=SS_TIMER(dev);s->counter=s->load=s->control=s->status=s->enable=s->wake=0;s->epoch=qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL);timer_del(s->alarm);irq_update(s);}
static uint64_t read_reg(void *opaque,hwaddr a,unsigned size){SSTimer *s=opaque;switch(a){
 case 0: return 0x50002100; /* v2 IP identification, not board identity */
 case 0x10:return 0;case 0x24:return s->status;case 0x28:return s->status&s->enable;
 case 0x2c:case 0x30:return s->enable;case 0x34:return s->wake;
 case 0x38:return s->control;case 0x3c:return current(s);case 0x40:return s->load;
 case 0x48:return 0; /* synchronous writes have no pending operations */
 case 0x54:return 0; /* nonposted mode */
 default:qemu_log_mask(LOG_UNIMP,"SS_MMIO_UNSUPPORTED timer read 0x%" HWADDR_PRIx "\n",a);return 0;
 }}
static void write_reg(void *opaque,hwaddr a,uint64_t value,unsigned size){SSTimer *s=opaque;uint32_t v=value;
 switch(a){case 0x10:if(v&1)reset(DEVICE(s));else if(v)goto unsupported;return;
 case 0x28:s->status&=~v;irq_update(s);return;
 case 0x2c:s->enable|=v&2; if(v&~2u)goto unsupported;irq_update(s);return;
 case 0x30:s->enable&=~v;irq_update(s);return;
 case 0x34:s->wake=v&2;return;
 case 0x38:if(v&~3u)goto unsupported;s->counter=current(s);s->epoch=qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL);s->control=v;schedule(s);return;
 case 0x3c:s->counter=v;s->epoch=qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL);schedule(s);return;
 case 0x40:s->load=v;return;
 case 0x44:s->counter=s->load;s->epoch=qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL);schedule(s);return;
 case 0x54:if(v)goto unsupported;return;
 default:break;
 }unsupported:qemu_log_mask(LOG_UNIMP,"SS_MMIO_UNSUPPORTED timer write 0x%" HWADDR_PRIx "=0x%x\n",a,v);
}
static const MemoryRegionOps ops={.read=read_reg,.write=write_reg,.endianness=DEVICE_LITTLE_ENDIAN,.valid.min_access_size=4,.valid.max_access_size=4,.impl.min_access_size=4,.impl.max_access_size=4};
static void init(Object *obj){SSTimer *s=SS_TIMER(obj);memory_region_init_io(&s->mmio,obj,&ops,s,"syncscan.timer2",0x1000);sysbus_init_mmio(SYS_BUS_DEVICE(obj),&s->mmio);sysbus_init_irq(SYS_BUS_DEVICE(obj),&s->irq);s->alarm=timer_new_ns(QEMU_CLOCK_VIRTUAL,expired,s);}
static void finalize(Object *obj){timer_free(SS_TIMER(obj)->alarm);}
static const VMStateDescription vmstate={.name=TYPE_SS_TIMER,.version_id=1,.minimum_version_id=1,.fields=(const VMStateField[]){VMSTATE_UINT32(counter,SSTimer),VMSTATE_UINT32(load,SSTimer),VMSTATE_UINT32(control,SSTimer),VMSTATE_UINT32(status,SSTimer),VMSTATE_UINT32(enable,SSTimer),VMSTATE_UINT32(wake,SSTimer),VMSTATE_INT64(epoch,SSTimer),VMSTATE_TIMER_PTR(alarm,SSTimer),VMSTATE_END_OF_LIST()}};
static void klass(ObjectClass *oc,const void *data){DeviceClass *dc=DEVICE_CLASS(oc);device_class_set_legacy_reset(dc,reset);dc->vmsd=&vmstate;}
static const TypeInfo type={.name=TYPE_SS_TIMER,.parent=TYPE_SYS_BUS_DEVICE,.instance_size=sizeof(SSTimer),.instance_init=init,.instance_finalize=finalize,.class_init=klass};
static void register_type(void){type_register_static(&type);}type_init(register_type)
