/* SPDX-License-Identifier: GPL-2.0-or-later
 * OMAP5-addressed component research board, NOT an APIM machine.
 * Reuses QEMU's Cortex-A15, GICv2, generic timer and serial-mm devices.
 * Address evidence: TI OMAP543x documentation and Linux omap5.dtsi.
 * No fake clock/DDR status registers, secure-monitor bypass, ROM, disks,
 * graphics, Ford software or vehicle interfaces are supplied.
 */
#include "qemu/osdep.h"
#include "qapi/error.h"
#include "hw/boards.h"
#include "hw/sysbus.h"
#include "hw/irq.h"
#include "hw/qdev-properties.h"
#include "hw/cpu/a15mpcore.h"
#include "hw/char/serial-mm.h"
#include "system/address-spaces.h"
#include "system/system.h"
#include "target/arm/cpu-qom.h"
#include "target/arm/cpu.h"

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
    serial_mm_init(memory, 0x48020000, 2, qdev_get_gpio_in(gic, 74),
                   48000000 / 16, serial_hd(0), DEVICE_LITTLE_ENDIAN);
}

static void syncscan_omap5_class_init(MachineClass *mc)
{
    mc->desc = "OMAP5 component research (CPU/GIC/UART/RAM only; NOT APIM)";
    mc->init = syncscan_omap5_init;
    mc->default_cpu_type = ARM_CPU_TYPE_NAME("cortex-a15");
    mc->default_ram_size = 256 * 1024 * 1024;
    mc->default_ram_id = "syncscan.omap5.ram";
    mc->max_cpus = 1; /* ROM-mediated secondary startup not implemented. */
    mc->default_cpus = 1;
}
DEFINE_MACHINE("syncscan-omap5-components", syncscan_omap5_class_init)
