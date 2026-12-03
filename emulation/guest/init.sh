#!/bin/sh
# Isolated reference Linux guest. No host disk, physical APIM or vehicle access.
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
exec </dev/console >/dev/console 2>&1
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t devtmpfs dev /dev
mkdir -p /run /mnt/internal /mnt/usb /srv/http
for module in virtio_mmio virtio_blk virtio_net xhci_pci usb_storage sd_mod vfat ext4; do modprobe "$module" 2>/dev/null || :; done
mdev -s
ip link set lo up
ip link set eth0 up
ip addr add 10.0.2.15/24 dev eth0
ip route add default via 10.0.2.2
printf '%s\n' 'SyncScan isolated ARM guest network' > /srv/http/network.txt
/usr/bin/arm-http &
# Only the dedicated empty virtual disk is formatted. No host block device exists.
if ! mount -t ext4 /dev/vda /mnt/internal 2>/dev/null; then
  mke2fs -q -F -t ext4 /dev/vda || { echo SSLAB_FATAL_FORMAT; poweroff -f; }
  mount -t ext4 /dev/vda /mnt/internal || { echo SSLAB_FATAL_MOUNT; poweroff -f; }
fi
printf '%s\n' baseline > /mnt/internal/checkpoint.txt
sync
echo SSLAB_READY
while read -r command; do
  case "$command" in
    probe) /usr/bin/arm-probe > /srv/http/probe.json; echo SSLAB_PROBE:$? ;;
    mount-usb)
      mounted=0
      for attempt in 1 2 3 4 5 6 7 8 9 10; do
        mdev -s
        count=0; device=
        for sysdisk in /sys/block/sd?; do
          [ -f "$sysdisk/removable" ] || continue
          [ "$(cat "$sysdisk/removable")" = 1 ] || continue
          count=$((count+1)); device=/dev/${sysdisk##*/}
        done
        if [ "$count" = 1 ] && mount -t vfat "$device" /mnt/usb; then mounted=1; break; fi
        sleep 0.1
      done
      [ "$mounted" = 1 ] && echo SSLAB_USB_MOUNTED || echo SSLAB_USB_FAILED ;;
    install)
      /usr/bin/lab-install install && echo SSLAB_INSTALLED || echo SSLAB_INSTALL_FAILED ;;
    run)
      /mnt/internal/releases/current/syncscan --snapshot > /srv/http/native.json
      code=$?
      /mnt/internal/releases/current/syncscan --simulate --apim-only --steps 10 > /srv/http/application.json
      simulation=$?
      echo SSLAB_TARGET:$code:$simulation ;;
    update) /usr/bin/lab-install update && echo SSLAB_UPDATED || echo SSLAB_UPDATE_FAILED ;;
    interrupted-update) /usr/bin/lab-install interrupted-update; echo SSLAB_INTERRUPTED ;;
    recover) /usr/bin/lab-install recover && echo SSLAB_RECOVERED || echo SSLAB_RECOVERY_FAILED ;;
    uninstall) /usr/bin/lab-install uninstall && echo SSLAB_UNINSTALLED || echo SSLAB_UNINSTALL_FAILED ;;
    production-discovery)
      mkdir -p /mnt/usb/production
      tar xzf /mnt/usb/DISCOV.TGZ -C /mnt/usb/production
      sh /mnt/usb/production/SyncMyMod/autoinstall.sh
      echo SSLAB_DISCOVERY_REFUSAL:$? ;;
    write-snapshot) echo changed > /mnt/internal/checkpoint.txt; sync; echo SSLAB_SNAPSHOT_CHANGED ;;
    read-snapshot) printf 'SSLAB_SNAPSHOT_VALUE:'; cat /mnt/internal/checkpoint.txt ;;
    low-storage) /usr/bin/lab-install low-storage && echo SSLAB_LOW_STORAGE_REFUSED || echo SSLAB_LOW_STORAGE_FAILED ;;
    usb-off) sync; umount /mnt/usb && echo SSLAB_USB_UNMOUNTED || echo SSLAB_USB_UNMOUNT_FAILED ;;
    export) printf '%s\n' 'SyncScan ARM Linux guest results finalized' > /mnt/usb/RESULT.TXT; sync; echo SSLAB_EXPORTED ;;
    shutdown) sync; echo SSLAB_SHUTDOWN; poweroff -f ;;
    *) echo SSLAB_UNKNOWN_COMMAND ;;
  esac
done
