"""Narrow high-speed-only extension of QEMU10.1.2's existing MIT hub model.
Original copyright/permission notice remains in the generated source. No TT,
low/full-speed tunnelling or USB compliance certification is claimed. All
unsupported requests retain the upstream real STALL path.
"""
import hashlib
ORIGINAL='799b0f481ad1cd4a4744f6582e31357d4a2367a8bb839e2b2b5c12f1df79b3e7'
PREVIOUS_OUTPUTS={'7901e2ef25b04852b92e6706b52d0f5051f23682bd7b7175b9ad95ba83302cbf'}
# Exact original digest is pinned below after inspection of the retained archive.
def transform(raw):
 if hashlib.sha256(raw).hexdigest()!=ORIGINAL:raise ValueError('Unreviewed QEMU hub source')
 text=raw.decode()
 def replace(old,new):
  nonlocal text
  if text.count(old)!=1:raise ValueError('Unexpected pinned QEMU hub structure')
  text=text.replace(old,new)
 replace('    bool port_power;','    bool port_power;\n    bool high_speed;')
 point='static const uint8_t qemu_hub_hub_descriptor[] ='
 extra='''/* SyncScan reference extension: all downstream devices must be HS. */
static const USBDescIface desc_iface_hub_hs = {
    .bInterfaceNumber = 0, .bNumEndpoints = 1, .bInterfaceClass = USB_CLASS_HUB,
    .eps = (USBDescEndpoint[]) {{
        .bEndpointAddress = USB_DIR_IN | 0x01,
        .bmAttributes = USB_ENDPOINT_XFER_INT,
        .wMaxPacketSize = 2, .bInterval = 12,
    }},
};
static const USBDescDevice desc_device_hub_hs = {
    .bcdUSB = 0x0200, .bDeviceClass = USB_CLASS_HUB, .bDeviceProtocol = 1,
    .bMaxPacketSize0 = 64, .bNumConfigurations = 1,
    .confs = (USBDescConfig[]) {{
        .bNumInterfaces = 1, .bConfigurationValue = 1,
        .bmAttributes = USB_CFG_ATT_ONE | USB_CFG_ATT_SELFPOWER,
        .nif = 1, .ifs = &desc_iface_hub_hs,
    }},
};
static const USBDesc desc_hub_hs = {
    .id = { .idVendor = 0x0409, .idProduct = 0x55aa, .bcdDevice = 0x0200,
            .iManufacturer = STR_MANUFACTURER, .iProduct = STR_PRODUCT,
            .iSerialNumber = STR_SERIALNUMBER },
    .full = &desc_device_hub, .high = &desc_device_hub_hs, .str = desc_strings,
};

'''
 replace(point,extra+point)
 replace('            usb_hub_port_clear(port, PORT_STAT_LOW_SPEED);\n        }','            usb_hub_port_clear(port, PORT_STAT_LOW_SPEED);\n        }\n        if (port->port.dev->speed == USB_SPEED_HIGH) {\n            usb_hub_port_set(port, PORT_STAT_HIGH_SPEED);\n        } else {\n            usb_hub_port_clear(port, PORT_STAT_HIGH_SPEED);\n        }')
 replace('    usb_hub_port_clear(port, PORT_STAT_CONNECTION);\n    usb_hub_port_clear(port, PORT_STAT_ENABLE);','    usb_hub_port_clear(port, PORT_STAT_HIGH_SPEED);\n    usb_hub_port_clear(port, PORT_STAT_LOW_SPEED);\n    usb_hub_port_clear(port, PORT_STAT_CONNECTION);\n    usb_hub_port_clear(port, PORT_STAT_ENABLE);')
 replace('    usb_desc_create_serial(dev);','    if (s->high_speed) { dev->usb_desc = &desc_hub_hs; }\n    usb_desc_create_serial(dev);')
 replace('                          USB_SPEED_MASK_LOW | USB_SPEED_MASK_FULL);','                          s->high_speed ? USB_SPEED_MASK_HIGH :\n                          USB_SPEED_MASK_LOW | USB_SPEED_MASK_FULL);')
 replace('    DEFINE_PROP_BOOL("port-power", USBHubState, port_power, false),','    DEFINE_PROP_BOOL("port-power", USBHubState, port_power, false),\n    DEFINE_PROP_BOOL("high-speed", USBHubState, high_speed, false),')
 replace('    uc->realize        = usb_hub_realize;','    uc->realize        = usb_hub_realize;\n    uc->handle_attach  = usb_desc_attach;')
 return text.encode()
