/* SPDX-License-Identifier: GPL-2.0-or-later
 * Reuse QEMU's LGPL2.1+ standard EHCI implementation at OMAP5's documented
 * EHCI address/SPI77. Not a PHY/TLL/UHH/PRCM or physical port qualification.
 */
#include "hw/usb/hcd-ehci.h"
static void omap_ehci_class(ObjectClass *oc,const void *data){SysBusEHCIClass *c=SYS_BUS_EHCI_CLASS(oc);c->capsbase=0;c->opregbase=0x10;c->portscbase=0x44;c->portnr=3;}
static const TypeInfo omap_ehci_type={.name="syncscan-omap5-ehci",.parent=TYPE_SYS_BUS_EHCI,.class_init=omap_ehci_class};
static void omap_ehci_register(void){type_register_static(&omap_ehci_type);}type_init(omap_ehci_register)
