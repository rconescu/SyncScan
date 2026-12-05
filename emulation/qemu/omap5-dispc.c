/* SPDX-License-Identifier: GPL-2.0-or-later
 * Independent OMAP DISPC single GFX plane scanout subset. Register facts from
 * Linux omapdrm/dss/dispc.h and dispc.c. No PowerVR, WFD, Qt or factory artwork.
 * Actual guest RAM -> native QEMU display surface; XRGB8888, contiguous rows.
 */
#include "qemu/osdep.h"
#include "hw/sysbus.h"
#include "hw/irq.h"
#include "qemu/log.h"
#include "qemu/timer.h"
#include "ui/console.h"
#include "system/address-spaces.h"
#include "qom/object.h"
#define TYPE_SS_DISPC "syncscan-omap5-dispc"
OBJECT_DECLARE_SIMPLE_TYPE(SSDispc,SS_DISPC)
struct SSDispc{SysBusDevice parent;MemoryRegion mmio;QemuConsole *console;QEMUTimer *tick;qemu_irq irq;uint32_t control,size,plane_size,base,attributes,row,pixel,status,enable;bool error;};
static void dispc_irq(SSDispc *s){qemu_set_irq(s->irq,!!(s->status&s->enable));}
static void display_update(void *opaque){SSDispc *s=opaque;unsigned w=(s->size&0xffff)+1,h=(s->size>>16)+1,y;DisplaySurface *surface;bool valid;
 if(!(s->control&1)||!(s->attributes&1))return;
 valid=w<=800&&h<=480&&s->plane_size==s->size&&s->attributes==17&&s->row==1&&s->pixel==1&&s->base>=0x80000000&&(uint64_t)s->base+(uint64_t)w*h*4<=0x90000000;
 if(!valid){s->status|=1u<<6;if(!s->error)qemu_log_mask(LOG_UNIMP,"SS_MMIO_UNSUPPORTED DISPC scanout configuration\n");s->error=true;dispc_irq(s);return;}
 s->error=false;qemu_console_resize(s->console,w,h);surface=qemu_console_surface(s->console);
 for(y=0;y<h;y++)if(address_space_read(&address_space_memory,s->base+y*w*4,MEMTXATTRS_UNSPECIFIED,surface_data(surface)+y*surface_stride(surface),w*4)!=MEMTX_OK){s->status|=1u<<6;dispc_irq(s);return;}
 dpy_gfx_update(s->console,0,0,w,h);s->control&=~(1u<<5);s->status|=3;dispc_irq(s);
}
static const GraphicHwOps display_ops={.gfx_update=display_update};
static void display_tick(void *opaque){SSDispc *s=opaque;if(s->control&1){display_update(s);timer_mod(s->tick,qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL)+16666667);}}
static void blank(SSDispc *s){DisplaySurface *p=qemu_console_surface(s->console);memset(surface_data(p),0,surface_stride(p)*surface_height(p));dpy_gfx_update(s->console,0,0,surface_width(p),surface_height(p));}
static void dispc_reset(DeviceState *d){SSDispc *s=SS_DISPC(d);s->control=s->size=s->plane_size=s->base=s->attributes=s->status=s->enable=0;s->row=s->pixel=1;s->error=false;timer_del(s->tick);blank(s);dispc_irq(s);}
static uint64_t dispc_read(void *p,hwaddr a,unsigned size){SSDispc *s=p;switch(a){case 0x14:return 1;case 0x18:return s->status;case 0x1c:return s->enable;case 0x40:return s->control;case 0x7c:return s->size;case 0x80:return s->base;case 0x8c:return s->plane_size;case 0xa0:return s->attributes;case 0xac:return s->row;case 0xb0:return s->pixel;default:qemu_log_mask(LOG_UNIMP,"SS_MMIO_UNSUPPORTED DISPC read 0x%" HWADDR_PRIx "\n",a);return 0;}}
static void dispc_write(void *p,hwaddr a,uint64_t v,unsigned size){SSDispc *s=p;switch(a){case 0x10:if(v&2)dispc_reset(DEVICE(s));return;case 0x18:s->status&=~v;dispc_irq(s);return;case 0x1c:s->enable=v;dispc_irq(s);return;case 0x40:if(v&~0x21u){qemu_log_mask(LOG_UNIMP,"SS_MMIO_UNSUPPORTED DISPC control bits\n");s->status|=1u<<6;dispc_irq(s);return;}s->control=v;if(v&1)timer_mod(s->tick,qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL)+16666667);else {timer_del(s->tick);blank(s);}return;case 0x7c:s->size=v;return;case 0x80:s->base=v;return;case 0x8c:s->plane_size=v;return;case 0xa0:s->attributes=v;return;case 0xac:s->row=v;return;case 0xb0:s->pixel=v;return;default:qemu_log_mask(LOG_UNIMP,"SS_MMIO_UNSUPPORTED DISPC write 0x%" HWADDR_PRIx "\n",a);}}
static const MemoryRegionOps dispc_ops={.read=dispc_read,.write=dispc_write,.endianness=DEVICE_LITTLE_ENDIAN,.valid.min_access_size=4,.valid.max_access_size=4,.impl.min_access_size=4,.impl.max_access_size=4};
static void dispc_init(Object *o){SSDispc *s=SS_DISPC(o);memory_region_init_io(&s->mmio,o,&dispc_ops,s,TYPE_SS_DISPC,0x1000);sysbus_init_mmio(SYS_BUS_DEVICE(o),&s->mmio);sysbus_init_irq(SYS_BUS_DEVICE(o),&s->irq);s->console=graphic_console_init(DEVICE(o),0,&display_ops,s);s->tick=timer_new_ns(QEMU_CLOCK_VIRTUAL,display_tick,s);qemu_console_resize(s->console,800,480);}
static void dispc_finalize(Object *o){timer_free(SS_DISPC(o)->tick);}
static const VMStateDescription dispc_vmstate={.name=TYPE_SS_DISPC,.unmigratable=true};
static void dispc_class(ObjectClass *oc,const void *data){DeviceClass *dc=DEVICE_CLASS(oc);device_class_set_legacy_reset(dc,dispc_reset);dc->vmsd=&dispc_vmstate;}
static const TypeInfo dispc_type={.name=TYPE_SS_DISPC,.parent=TYPE_SYS_BUS_DEVICE,.instance_size=sizeof(SSDispc),.instance_init=dispc_init,.instance_finalize=dispc_finalize,.class_init=dispc_class};
static void dispc_register(void){type_register_static(&dispc_type);}type_init(dispc_register)
