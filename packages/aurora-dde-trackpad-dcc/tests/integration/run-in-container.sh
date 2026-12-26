#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The plugin inside the real Control Center, against the fake helper.
#
# ONLY FOR A THROWAWAY CONTAINER, as root: it installs the plugin into /usr and
# replaces /usr/bin/pkexec and the helper of aurora-dde-trackpad with the
# fakes of ../. It refuses to run anywhere else.
#
# Needs: the build dependencies of the spec, dde-control-center, Xvfb, xdotool,
# ImageMagick, dbus-daemon, python3-dbusmock, python3-gobject-base, procps-ng
# and, for the last step, glibc-langpack-pt.
#
#   run-in-container.sh SOURCE_DIR OUTPUT_DIR
#
# Writes one screenshot per step into OUTPUT_DIR and fails on the first step
# whose helper calls or log lines are not the expected ones. The clicks assume
# the window geometry the Control Center takes on a 1280x900 screen without a
# window manager.
set -euo pipefail

src=$(realpath "$1")
out=$(realpath "$2")
[ -e /run/.containerenv ] || [ -e /.dockerenv ] || { echo "not a container: refusing to run" >&2; exit 1; }
[ "$(id -u)" = 0 ] || { echo "needs root (in the container)" >&2; exit 1; }

helper=/usr/libexec/aurora-dde-trackpad/aurora-trackpad-click
dcc=/usr/libexec/deepin/dde-control-center
bus=org.deepin.dde.ControlCenter1
work=$(mktemp -d)
export FAKE_TRACKPAD=$work/pad XDG_RUNTIME_DIR=$work/run
export DISPLAY=:97 QT_QPA_PLATFORM=xcb QT_QUICK_BACKEND=software LC_ALL=C.UTF-8
mkdir -p "$FAKE_TRACKPAD" "$XDG_RUNTIME_DIR" "$out"
chmod 700 "$XDG_RUNTIME_DIR"

cmake -S "$src" -B "$work/build" -GNinja -DCMAKE_INSTALL_PREFIX=/usr -DBUILD_TESTING=OFF >"$work/cmake.log" 2>&1
cmake --build "$work/build" >>"$work/cmake.log" 2>&1
cmake --install "$work/build" >>"$work/cmake.log" 2>&1
install -Dm755 "$src/tests/fake-helper" $helper
install -m755 "$src/tests/fake-pkexec" /usr/bin/pkexec

Xvfb $DISPLAY -screen 0 1280x900x24 >"$work/xvfb.log" 2>&1 &
pids=$!
export DBUS_SESSION_BUS_ADDRESS=$(dbus-daemon --session --fork --print-address --print-pid=3 3>"$work/bus.pid")
trap 'kill $pids $(cat "$work/bus.pid") 2>/dev/null; pkill -f "^$dcc" 2>/dev/null; true' EXIT
python3 "$src/tests/integration/mock-inputdevices.py" >"$work/mock.log" 2>&1 &
pids="$pids $!"
sleep 2

start() { # [VAR=value...]
    pkill -f "^$dcc" 2>/dev/null && sleep 1
    : >"$FAKE_TRACKPAD/log"
    : >"$FAKE_TRACKPAD/pkexec-log"
    env "$@" $dcc -s -p MouseAndTouchpad/Touchpad -P mouse -P auroraTrackpad >"$work/dcc.log" 2>&1 &
    sleep 7
}
page() {
    dbus-send --session --print-reply --dest=$bus /org/deepin/dde/ControlCenter1 $bus.ShowPage "string:$1" >/dev/null
    sleep 3
}
click() { xdotool mousemove "$1" "$2" click 1; sleep 2; }
shot() { xdotool mousemove 500 400; sleep 0.5; import -window root -crop 630x530+325+185 +repage "$out/$1.png"; }
expect() { # DESCRIPTION COMMAND...
    local what=$1
    shift
    if "$@"; then echo "ok   $what"; else echo "FAIL $what"; tail -5 "$work/dcc.log"; exit 1; fi
}
logged() { grep -q "aurora.dde.trackpad.*$1" "$work/dcc.log"; }
last_logged() { grep "aurora.dde.trackpad" "$work/dcc.log" | tail -1 | grep -q "$1"; }
no_changes() { [ ! -s "$FAKE_TRACKPAD/pkexec-log" ]; }
value() { [ "$(cat "$FAKE_TRACKPAD/$1")" = "$2" ]; }
no_qml_errors() { ! grep -E "auroraTrackpad.*(Error|error)|AuroraTrackpad[A-Za-z]*\.qml" "$work/dcc.log"; }

echo firm >"$FAKE_TRACKPAD/level"
start
expect "host-controlled: section shown" logged "click settings available"
expect "no QML error from the plugin" no_qml_errors
shot 1-host-controlled

click 860 603            # open Click Level
shot 2-click-level-open
xdotool mousemove 805 615 click 1; sleep 2   # Light
expect "Click Level set to light through pkexec" value level light
shot 3-light

click 860 651            # open Force Click: the popup puts F13 at this very spot
shot 4-force-click-open
xdotool mousemove 860 651 click 1; sleep 2   # F13
expect "Force Click key saved as f13" value saved f13
shot 5-f13-after-restart

echo deny >"$FAKE_TRACKPAD/polkit"
click 860 603
xdotool mousemove 805 675 click 1; sleep 2   # Firm
expect "polkit denied: level unchanged" value level light
expect "polkit denied: logged" logged "change failed with status 127"
shot 6-permission-denied
echo allow >"$FAKE_TRACKPAD/polkit"

echo firmware >"$FAKE_TRACKPAD/mode"
page MouseAndTouchpad/MouseAndTouchpadMouse
page MouseAndTouchpad/Touchpad
expect "turned firmware-controlled while open: section removed" last_logged "not available.*Firmware controls clicks"
shot 7-firmware-controlled-live

echo host >"$FAKE_TRACKPAD/mode"
page MouseAndTouchpad/MouseAndTouchpadMouse
page MouseAndTouchpad/Touchpad
expect "host-controlled again: section back" last_logged "click settings available"

echo firmware >"$FAKE_TRACKPAD/mode"
start
expect "firmware-controlled from the start: nothing shown" logged "not available.*Firmware controls clicks"
expect "firmware-controlled: no change attempted" no_changes
expect "no QML error from the plugin" no_qml_errors
shot 8-firmware-controlled

rm $helper
start
expect "helper missing: nothing shown" logged "not available"
expect "no QML error from the plugin" no_qml_errors
shot 9-helper-missing

install -m755 "$src/tests/fake-helper" $helper
printf 'host\n' >"$FAKE_TRACKPAD/mode"
printf 'info\n' >"$FAKE_TRACKPAD/live"
printf 'info\n' >"$FAKE_TRACKPAD/saved"
if locale -a | grep -qi '^pt_BR\.utf'; then
    start LC_ALL=pt_BR.UTF-8 LANG=pt_BR.UTF-8 LANGUAGE=pt_BR
    expect "pt_BR: section shown" logged "click settings available"
    shot 10-pt-br
fi
echo "all steps passed; screenshots in $out"
