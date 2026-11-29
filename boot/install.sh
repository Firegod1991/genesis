#!/bin/sh
# Put Firstlight on a Debian, Ubuntu or Raspberry Pi OS system, so it starts straight into Genesis:
# the console takes the screen, and the Genesis drive is found and started by itself.
#
#   sudo sh boot/install.sh                  this machine. The console takes the screen now and at every start
#   sudo sh boot/install.sh --uninstall      give the screen back to the usual login
#   sh boot/install.sh --root DIR --image    into a system image being built (writes files only)
#
# Genesis comes along: this copy of it goes to /opt/genesis, so the console and the search for the drive
# work with the drive unplugged. The drive's own Genesis program still runs Genesis when the drive has one.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/.." && pwd)
root=/
image=no
action=install

while [ $# -gt 0 ]; do
  case "$1" in
    --root) root=$2; shift 2 ;;
    --image) image=yes; shift ;;
    --uninstall) action=uninstall; shift ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "install.sh: unknown option $1" >&2; exit 2 ;;
  esac
done

if [ "$(id -u)" != 0 ]; then
  echo "install.sh needs root: sudo sh $0 $*" >&2
  exit 1
fi

units="$root/etc/systemd/system"
wants="$units/multi-user.target.wants"
live=no
[ "$root" = / ] && [ "$image" = no ] && [ -d /run/systemd/system ] && live=yes

if [ "$action" = uninstall ]; then
  if [ "$live" = yes ]; then
    systemctl disable --now firstlight-console@tty1.service firstlight.service 2>/dev/null || true
  fi
  rm -f "$wants/firstlight.service" "$wants/firstlight-console@tty1.service" "$wants/firstlight-console@ttyS0.service"
  rm -rf "$units/firstlight.service" "$units/firstlight-console@.service" "$units/firstlight-console@tty1.service.d" \
         "$units/firstlight-console@ttyS0.service.d"
  for masked in getty@tty1.service serial-getty@ttyS0.service; do
    [ "$(readlink "$units/$masked" 2>/dev/null)" = /dev/null ] && rm -f "$units/$masked"
  done
  rm -f "$root/usr/local/bin/firstlight"
  [ "$(readlink "$root/usr/local/bin/genesis" 2>/dev/null)" = /opt/genesis/bin/genesis ] && rm -f "$root/usr/local/bin/genesis"
  rm -rf "$root/opt/genesis"
  if [ "$live" = yes ]; then
    systemctl daemon-reload
    systemctl start getty@tty1.service || true
  fi
  echo "Firstlight is off this machine. The usual login is back on the screen."
  exit 0
fi

command -v python3 >/dev/null 2>&1 || [ "$image" = yes ] || {
  echo "Firstlight needs python3. Install it first: sudo apt install python3" >&2
  exit 1
}

# Genesis, with Firstlight inside it, to /opt/genesis: in a checkout, what git would keep (never the vault or a
# build left behind), else every file.
mkdir -p "$root/opt"
rm -rf "$root/opt/genesis.new"
mkdir "$root/opt/genesis.new"
if [ -d "$src/.git" ] && command -v git >/dev/null 2>&1; then
  git -C "$src" ls-files -z --cached --others --exclude-standard \
    | (cd "$src" && xargs -0 tar -cf - --no-recursion --ignore-failed-read) | tar -xf - -C "$root/opt/genesis.new"
else
  (cd "$src" && tar -cf - --exclude=./.git --exclude=./vault --exclude='*/__pycache__' .) | tar -xf - -C "$root/opt/genesis.new"
fi
if [ -d "$root/opt/genesis/vault" ]; then
  mv "$root/opt/genesis/vault" "$root/opt/genesis.new/vault"  # a Genesis carried on the stick stays
fi
rm -rf "$root/opt/genesis"
mv "$root/opt/genesis.new" "$root/opt/genesis"
chmod 755 "$root/opt/genesis/bin/genesis" "$root/opt/genesis/bin/firstlight"
mkdir -p "$root/usr/local/bin"
ln -sf /opt/genesis/bin/firstlight "$root/usr/local/bin/firstlight"
# A genesis command the machine already has, from Genesis's own install.sh, stays as it is.
[ -e "$root/usr/local/bin/genesis" ] || [ -L "$root/usr/local/bin/genesis" ] \
  || ln -s /opt/genesis/bin/genesis "$root/usr/local/bin/genesis"

# The boot service and the console on the screen. The console on the serial line only runs when the boot
# menu asks for it with firstlight.serial, for virtual machines and servers with no screen.
mkdir -p "$wants" "$units/firstlight-console@tty1.service.d" "$units/firstlight-console@ttyS0.service.d"
cp "$here/system/firstlight.service" "$here/system/firstlight-console@.service" "$units/"
printf '[Service]\nEnvironment=TERM=linux\nTTYVTDisallocate=yes\n' > "$units/firstlight-console@tty1.service.d/screen.conf"
printf '[Unit]\nConditionKernelCommandLine=firstlight.serial\n[Service]\nEnvironment=TERM=vt220\n' \
  > "$units/firstlight-console@ttyS0.service.d/serial.conf"
ln -sf ../firstlight.service "$wants/firstlight.service"
ln -sf ../firstlight-console@.service "$wants/firstlight-console@tty1.service"
ln -sf ../firstlight-console@.service "$wants/firstlight-console@ttyS0.service"
ln -sf /dev/null "$units/getty@tty1.service"
if [ "$image" = yes ]; then
  ln -sf /dev/null "$units/serial-getty@ttyS0.service"
fi
if [ ! -e "$root/etc/firstlight.conf" ]; then
  cat > "$root/etc/firstlight.conf" <<'EOF'
# Firstlight settings. The boot menu can change any of them for one start: firstlight.hotspot=off
#
# hotspot  auto: become a WiFi network when there is no other and the machine has WiFi. on, or off
# wait     seconds to wait for a Genesis drive before the stick's own Genesis starts
# vault    a vault to use before looking on any drive, by its path
hotspot=auto
wait=20
EOF
fi

if [ "$live" = yes ]; then
  missing=""
  for tool in lsblk nmcli pdftotext; do
    command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
  done
  [ -n "$missing" ] && echo "Works without them, better with them:$missing (sudo apt install util-linux network-manager poppler-utils)"
  systemctl daemon-reload
  systemctl stop getty@tty1.service 2>/dev/null || true
  systemctl restart firstlight.service
  systemctl restart firstlight-console@tty1.service
  echo "Firstlight is on. The screen shows its console now, and at every start."
  echo "The console from here, over SSH: firstlight console. To undo: sudo sh $0 --uninstall"
fi
