/* SPDX-License-Identifier: GPL-2.0-or-later
 * OMAP5-addressed component research board, NOT an APIM machine.
 * Reuses QEMU's Cortex-A15, GICv2, generic timer and serial-mm devices.
 * Address evidence: TI OMAP543x documentation and Linux omap5.dtsi.
 * Functional timer/PIO eMMC/scanout subsets are explicit, not a full APIM.
 * No secure-monitor bypass, proprietary ROM or Ford software is supplied.
 */
#include "qemu/osdep.h"
#include "qapi/error.h"
#include "hw/boards.h"
#include "hw/arm/boot.h"
#include "hw/sysbus.h"
#include "hw/irq.h"
#include "hw/qdev-properties.h"
#include "hw/qdev-properties-system.h"
#include "system/blockdev.h"
#include "hw/cpu/a15mpcore.h"
#include "hw/char/serial-mm.h"
#include "system/address-spaces.h"
#include "system/system.h"
#include "target/arm/cpu-qom.h"
#include "target/arm/cpu.h"

/* Separate translation unit is compiled into the reviewed board target. */
#include "omap5-timer.c"
#include "omap5-hsmmc.c"
#include "omap5-dispc.c"
#include "omap5-ehci.c"

static void syncscan_omap5_init(MachineState *machine)
{
    Object *cpu = object_new(machine->cpu_type);
    DeviceState *gic;
    SysBusDevice *bus;
    MemoryRegion *sram = g_new(MemoryRegion, 1);
    MemoryRegion *memory = get_system_memory();
    object_property_set_int(cpu, "reset-cbar", 0x48210000, &error_fatal);
    qdev_realize(DEVICE(cpu), NULL, &error_fatal);
    gic = qdev_new(TYPE_A15MPCORE_PRIV);
    qdev_prop_set_uint32(gic, "num-cpu", 1);
    qdev_prop_set_uint32(gic, "num-irq", 192); /* 160 external + 32 local */
    bus = SYS_BUS_DEVICE(gic);
    sysbus_realize_and_unref(bus, &error_fatal);
    sysbus_mmio_map(bus, 0, 0x48210000);
    sysbus_connect_irq(bus, 0, qdev_get_gpio_in(DEVICE(cpu), ARM_CPU_IRQ));
    sysbus_connect_irq(bus, 1, qdev_get_gpio_in(DEVICE(cpu), ARM_CPU_FIQ));
    sysbus_connect_irq(bus, 2, qdev_get_gpio_in(DEVICE(cpu), ARM_CPU_VIRQ));
    sysbus_connect_irq(bus, 3, qdev_get_gpio_in(DEVICE(cpu), ARM_CPU_VFIQ));
    memory_region_add_subregion(memory, 0x80000000, machine->ram);
    memory_region_init_ram(sram, NULL, "syncscan.omap5.sram", 0x20000, &error_fatal);
    memory_region_add_subregion(memory, 0x40300000, sram);
    /* Common UART3 register subset only, not full OMAP UART/clock emulation. */
    /* Timer2: TI OMAP5430 SYS/BIOS table, SPI38 -> GIC ID70. */
    sysbus_create_simple(TYPE_SS_TIMER, 0x48032000, qdev_get_gpio_in(gic,38));
    {
        DeviceState *mmc = sysbus_create_simple(TYPE_SS_MMC, 0x480b4000, qdev_get_gpio_in(gic,86));
        DriveInfo *drive=drive_get(IF_SD,0,0);
        if(drive){DeviceState *card=qdev_new(TYPE_EMMC);qdev_prop_set_drive_err(card,"drive",blk_by_legacy_dinfo(drive),&error_fatal);qdev_realize_and_unref(card,BUS(&SS_MMC(mmc)->bus),&error_fatal);}
    }
    sysbus_create_simple(TYPE_SS_DISPC,0x58001000,qdev_get_gpio_in(gic,25));
    {
        DeviceState *ehci=qdev_new("syncscan-omap5-ehci");
        MemoryRegion *alias=g_new(MemoryRegion,1);
        sysbus_realize_and_unref(SYS_BUS_DEVICE(ehci),&error_fatal);
        memory_region_init_alias(alias,OBJECT(machine),"syncscan.ehci.window",sysbus_mmio_get_region(SYS_BUS_DEVICE(ehci),0),0,0x400);
        memory_region_add_subregion(memory,0x4a064c00,alias);
        sysbus_connect_irq(SYS_BUS_DEVICE(ehci),0,qdev_get_gpio_in(gic,77));
    }
    serial_mm_init(memory, 0x48020000, 2, qdev_get_gpio_in(gic, 74),
                   48000000 / 16, serial_hd(0), DEVICE_LITTLE_ENDIAN);
    if(machine->kernel_filename){
        struct arm_boot_info *boot=g_new0(struct arm_boot_info,1);
        boot->ram_size=machine->ram_size;boot->loader_start=0x80000000;boot->board_id=-1;boot->psci_conduit=QEMU_PSCI_CONDUIT_SMC;
        arm_load_kernel(ARM_CPU(cpu),machine,boot);
    }

}

static void syncscan_omap5_class_init(MachineClass *mc)
{
    mc->desc = "OMAP5 component research (functional reference subset; NOT complete APIM)";
    mc->init = syncscan_omap5_init;
    mc->default_cpu_type = ARM_CPU_TYPE_NAME("cortex-a15");
    mc->default_ram_size = 256 * 1024 * 1024;
    mc->default_ram_id = "syncscan.omap5.ram";
    mc->max_cpus = 1; /* ROM-mediated secondary startup not implemented. */
    mc->default_cpus = 1;
}
DEFINE_MACHINE("syncscan-omap5-components", syncscan_omap5_class_init)
