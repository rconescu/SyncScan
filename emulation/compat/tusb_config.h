/* Independent polled standard-EHCI reference, not a physical APIM USB driver. */
#ifndef SS_TUSB_CONFIG_H
#define SS_TUSB_CONFIG_H
#define CFG_TUSB_MCU OPT_MCU_NONE
#define CFG_TUSB_OS OPT_OS_NONE
#define CFG_TUSB_DEBUG 0
#define CFG_TUH_ENABLED 1
#define CFG_TUD_ENABLED 0
#define CFG_TUH_MAX_SPEED OPT_MODE_HIGH_SPEED
#ifndef CFG_TUH_DEVICE_MAX
#define CFG_TUH_DEVICE_MAX 1
#endif
#define CFG_TUH_ENDPOINT_MAX 4
#define CFG_TUH_HID 1
#ifndef CFG_TUH_HUB
#define CFG_TUH_HUB 0
#endif
#define CFG_TUH_ENUMERATION_BUFSIZE 256
#define CFG_TUH_HID_EPIN_BUFSIZE 64
#define CFG_TUH_HID_EPOUT_BUFSIZE 64
#define TUP_USBIP_EHCI 1
#define TUP_RHPORT_HIGHSPEED 1
#endif
