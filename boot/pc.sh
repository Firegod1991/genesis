#!/bin/bash
# Build Firstlight for PCs: one image that starts any 64 bit PC, with an old BIOS or with UEFI, Secure Boot on or
# off, straight into Genesis. Write it to a USB stick (Raspberry Pi Imager, balenaEtcher, Rufus or dd), copy it onto
# a Ventoy stick, or start a virtual machine from it.
#
#   sudo bash boot/pc.sh                          dist/firstlight-amd64.iso
#   sudo bash boot/pc.sh --pocket /path/vault     with a Genesis vault inside, for a stick that has no drive to find
#
# Builds on Debian or Ubuntu with: debootstrap squashfs-tools xorriso grub-pc-bin grub-common mtools dosfstools
# Takes about ten minutes and 4 GB of scratch space; the image is about 400 MB.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/.." && pwd)
suite=trixie
mirror=http://deb.debian.org/debian
named_mirror=""
work=/var/tmp/firstlight-build
out="$src/dist"
base=""
pocket=""
level=19

usage() { sed -n '2,10p' "$0"; }
while [ $# -gt 0 ]; do
  case "$1" in
    --suite) suite=$2; shift 2 ;;
    --mirror) mirror=$2; named_mirror=$2; shift 2 ;;
    --work) work=$2; shift 2 ;;
    --out) out=$2; shift 2 ;;
    --base) base=$2; shift 2 ;;        # a finished debootstrap to start from, to build again quickly
    --pocket) pocket=$2; shift 2 ;;
    --fast) level=3; shift ;;          # quicker to build, larger to download
    -h|--help) usage; exit 0 ;;
    *) echo "pc.sh: unknown option $1" >&2; usage >&2; exit 2 ;;
  esac
done

[ "$(id -u)" = 0 ] || { echo "pc.sh needs root: sudo bash $0" >&2; exit 1; }
for tool in debootstrap mksquashfs xorriso grub-mkimage mkfs.vfat mcopy; do
  command -v "$tool" >/dev/null || { echo "pc.sh needs $tool. On Debian or Ubuntu: sudo apt install debootstrap squashfs-tools xorriso grub-pc-bin grub-common mtools dosfstools" >&2; exit 1; }
done
[ -f /usr/lib/grub/i386-pc/boot_hybrid.img ] || { echo "pc.sh needs grub-pc-bin for the BIOS start" >&2; exit 1; }
if [ -n "$pocket" ] && [ ! -d "$pocket/.genesis" ]; then
  echo "pc.sh: $pocket is not a Genesis vault (no .genesis folder in it)" >&2
  exit 1
fi

version=$(PYTHONPATH="$src" python3 -c 'import firstlight; print(firstlight.__version__)')
stamp=$(date -u +%Y-%m-%d)
rootfs="$work/rootfs"
iso="$work/iso"
log() { printf '\n== %s\n' "$*"; }

cleanup() {
  for m in dev/pts dev proc sys run; do
    mountpoint -q "$rootfs/$m" 2>/dev/null && umount -l "$rootfs/$m"
  done
  return 0
}
trap cleanup EXIT

in_root() { chroot "$rootfs" /usr/bin/env -i HOME=/root PATH=/usr/sbin:/usr/bin:/sbin:/bin LANG=C.UTF-8 \
  DEBIAN_FRONTEND=noninteractive "$@"; }

# ---------------------------------------------------------------- a small Debian
log "Debian $suite for amd64"
cleanup
rm -rf "$rootfs" "$iso"
mkdir -p "$work" "$out"
if [ -n "$base" ]; then
  cp -a "$base" "$rootfs"
else
  # With no mirror named, debootstrap checks Debian's signature on what it brings with this machine's Debian
  # keyring, and on a machine with none it brings the same files over HTTPS instead of plain HTTP.
  debootstrap --variant=minbase --arch=amd64 --components=main,contrib,non-free,non-free-firmware \
    "$suite" "$rootfs" ${named_mirror:+"$named_mirror"}
fi
for m in proc sys dev dev/pts run; do mkdir -p "$rootfs/$m"; done
mount -t proc proc "$rootfs/proc"
mount -t sysfs sys "$rootfs/sys"
mount --bind /dev "$rootfs/dev"
mount --bind /dev/pts "$rootfs/dev/pts"
mount -t tmpfs tmpfs "$rootfs/run"

cat > "$rootfs/etc/apt/sources.list" <<EOF
deb $mirror $suite main contrib non-free non-free-firmware
deb $mirror $suite-updates main contrib non-free non-free-firmware
deb http://security.debian.org/debian-security $suite-security main contrib non-free non-free-firmware
EOF
# No manual pages, no documentation, no translations of programs: nobody reads them on this screen.
cat > "$rootfs/etc/dpkg/dpkg.cfg.d/firstlight-small" <<'EOF'
path-exclude=/usr/share/doc/*
path-include=/usr/share/doc/*/copyright
path-exclude=/usr/share/man/*
path-exclude=/usr/share/info/*
path-exclude=/usr/share/locale/*
path-include=/usr/share/locale/locale.alias
path-exclude=/usr/share/lintian/*
EOF
printf '#!/bin/sh\nexit 101\n' > "$rootfs/usr/sbin/policy-rc.d"  # nothing starts inside the build
chmod 755 "$rootfs/usr/sbin/policy-rc.d"
in_root debconf-set-selections <<'EOF'
keyboard-configuration keyboard-configuration/layoutcode string us
keyboard-configuration keyboard-configuration/modelcode string pc105
console-setup console-setup/charmap47 select UTF-8
console-setup console-setup/codeset47 select Guess optimal character set
console-setup console-setup/fontface47 select TerminusBold
console-setup console-setup/fontsize-fb47 select 8x16
tzdata tzdata/Areas select Etc
tzdata tzdata/Zones/Etc select UTC
EOF

log "The kernel, the live start, Python, the network, the firmware for WiFi cards"
in_root apt-get update -q
in_root apt-get install -y -q --no-install-recommends \
  linux-image-amd64 live-boot live-boot-initramfs-tools initramfs-tools systemd-sysv udev dbus kmod \
  python3 network-manager wpasupplicant dnsmasq-base nftables iw wireless-regdb rfkill iproute2 iputils-ping \
  firmware-linux-free firmware-iwlwifi firmware-realtek firmware-atheros firmware-brcm80211 firmware-mediatek \
  e2fsprogs exfatprogs dosfstools ntfs-3g zstd xz-utils ca-certificates poppler-utils \
  console-setup kbd keyboard-configuration procps psmisc pciutils usbutils less nano

log "The signed programs that start a PC with Secure Boot on"
efi_debs="$work/efi-debs"
rm -rf "$efi_debs"
mkdir -p "$efi_debs"
in_root sh -c 'mkdir -p /tmp/efi && cd /tmp/efi && apt-get download shim-signed shim-helpers-amd64-signed grub-efi-amd64-signed'
mv "$rootfs"/tmp/efi/*.deb "$efi_debs/"
rm -rf "$rootfs/tmp/efi"
for deb in "$efi_debs"/*.deb; do dpkg-deb -x "$deb" "$efi_debs/x"; done

log "Firstlight and Genesis"
echo genesis > "$rootfs/etc/hostname"
printf '127.0.0.1\tlocalhost\n127.0.1.1\tgenesis\n::1\tlocalhost ip6-localhost ip6-loopback\n' > "$rootfs/etc/hosts"
mkdir -p "$rootfs/etc/NetworkManager/conf.d" "$rootfs/etc/systemd/journald.conf.d" \
  "$rootfs/etc/systemd/system/getty@tty2.service.d"
printf '[main]\nplugins=keyfile\n\n[ifupdown]\nmanaged=true\n' > "$rootfs/etc/NetworkManager/conf.d/firstlight.conf"
printf '[Journal]\nStorage=volatile\nRuntimeMaxUse=32M\n' > "$rootfs/etc/systemd/journald.conf.d/firstlight.conf"
# A shell on the second screen (Ctrl Alt F2) for when something needs mending by hand. $TERM is for systemd.
# shellcheck disable=SC2016
printf '[Service]\nExecStart=\nExecStart=-/sbin/agetty --autologin root --noclear %%I $TERM\n' \
  > "$rootfs/etc/systemd/system/getty@tty2.service.d/recovery.conf"
cat > "$rootfs/etc/issue" <<'EOF'
Firstlight: Genesis, started from a stick. The console is on the first screen: Ctrl Alt F1.

EOF
cat > "$rootfs/root/.profile" <<'EOF'
echo "Firstlight recovery shell. The console is on the first screen: Ctrl Alt F1. firstlight status says what it is doing."
EOF
for unit in apt-daily.timer apt-daily-upgrade.timer e2scrub_all.timer e2scrub_reap.service fstrim.timer \
            dpkg-db-backup.timer NetworkManager-wait-online.service systemd-networkd-wait-online.service \
            man-db.timer logrotate.timer; do
  ln -sf /dev/null "$rootfs/etc/systemd/system/$unit"
done
sh "$here/install.sh" --root "$rootfs" --image
if [ -n "$pocket" ]; then
  log "A Genesis vault inside the image: $pocket"
  mkdir -p "$rootfs/opt/genesis/vault"
  cp -a "$pocket/." "$rootfs/opt/genesis/vault/"
fi
printf 'Firstlight %s, built %s from Genesis %s\n' "$version" "$stamp" \
  "$(git -C "$src" rev-parse --short HEAD 2>/dev/null || echo unknown)" > "$rootfs/etc/firstlight-release"

log "The start of the system: an initramfs that finds the stick and the system on it"
in_root update-initramfs -u -k all
in_root apt-get clean
rm -rf "$rootfs/var/lib/apt/lists/"* "$rootfs/var/cache/apt/"*.bin "$rootfs/var/log/"*.log "$rootfs/tmp/"* \
  "$rootfs/usr/sbin/policy-rc.d" "$rootfs/root/.bash_history"
: > "$rootfs/etc/machine-id"  # every start makes its own
cleanup

log "The image"
mkdir -p "$iso/live" "$iso/boot/grub/i386-pc" "$iso/.disk"
kernel=$(find "$rootfs/boot" -maxdepth 1 -name 'vmlinuz-*' | sort -V | tail -n 1)
initrd=$(find "$rootfs/boot" -maxdepth 1 -name 'initrd.img-*' | sort -V | tail -n 1)
cp "$kernel" "$iso/live/vmlinuz"
cp "$initrd" "$iso/live/initrd.img"
printf 'Firstlight %s amd64 %s\n' "$version" "$stamp" > "$iso/.disk/info"
cp "$rootfs/etc/firstlight-release" "$iso/firstlight.txt"
sed "s/@VERSION@/$version/" "$here/grub.cfg" > "$iso/boot/grub/grub.cfg"
mksquashfs "$rootfs" "$iso/live/filesystem.squashfs" -noappend -comp zstd -Xcompression-level "$level" -b 1M \
  -wildcards -e 'boot/*' 'proc/*' 'sys/*' 'dev/*' 'run/*' 'tmp/*'

# An old BIOS starts GRUB from the disc's own boot record, then reads the menu above.
cp /usr/lib/grub/i386-pc/*.mod /usr/lib/grub/i386-pc/*.lst "$iso/boot/grub/i386-pc/"
grub-mkimage -O i386-pc-eltorito -p /boot/grub -o "$iso/boot/grub/i386-pc/eltorito.img" \
  biosdisk iso9660 part_msdos part_gpt normal search search_fs_file configfile linux echo test serial terminal gzio \
  sleep halt reboot ls cat
# UEFI starts Debian's signed shim, which starts Debian's signed GRUB, which finds /.disk/info and reads the same menu.
efiimg="$iso/boot/grub/efi.img"
x="$efi_debs/x"
rm -f "$efiimg"
mkfs.vfat -C -n FIRSTLIGHT "$efiimg" 8192 >/dev/null
mmd -i "$efiimg" ::/EFI ::/EFI/BOOT
mcopy -i "$efiimg" "$x/usr/lib/shim/shimx64.efi.signed" ::/EFI/BOOT/BOOTX64.EFI
mcopy -i "$efiimg" "$x/usr/lib/shim/mmx64.efi.signed" ::/EFI/BOOT/mmx64.efi
mcopy -i "$efiimg" "$x/usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed" ::/EFI/BOOT/grubx64.efi

name="firstlight-amd64.iso"
[ -n "$pocket" ] && name="firstlight-amd64-pocket.iso"
rm -f "$out/$name"
xorriso -as mkisofs -iso-level 3 -full-iso9660-filenames -joliet -joliet-long -rational-rock -volid FIRSTLIGHT \
  -b boot/grub/i386-pc/eltorito.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info \
  --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img \
  --efi-boot boot/grub/efi.img -efi-boot-part --efi-boot-image --protective-msdos-label \
  -o "$out/$name" "$iso"
(cd "$out" && sha256sum "$name" > "$name.sha256")
log "Done: $out/$name ($(du -h "$out/$name" | cut -f1))"
