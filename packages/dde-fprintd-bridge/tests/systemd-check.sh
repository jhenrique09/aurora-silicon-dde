#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Integration check of the installed package under a real systemd, system
# bus and polkit, with a mock fprintd.  Meant for a throwaway container
# booted with systemd (run as root inside it), never for a real machine:
# it masks fprintd.service and adds a bus policy and a user.
#
# Needs: the dde-fprintd-bridge package installed, fprintd (for its bus
# policy and polkit actions), polkit, python3-dbusmock, python3-gobject.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
unit=dde-fprintd-bridge.service
fp=/org/deepin/dde/Authenticate1/Fingerprint
fpi=org.deepin.dde.Authenticate1.Fingerprint
dev=/net/reactivated/Fprint/Device/1

fail() { echo "FAIL: $*"; exit 1; }
ok() { echo "ok: $*"; }

systemctl is-system-running --wait >/dev/null 2>&1 || true
systemctl mask --now fprintd.service >/dev/null 2>&1
id tester >/dev/null 2>&1 || useradd -m tester

# Let root drive the mock's control interfaces on the system bus.
cat > /etc/dbus-1/system.d/zz-mock-fprintd-test.conf <<'XML'
<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-BUS Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <policy user="root">
    <allow send_destination="net.reactivated.Fprint"/>
  </policy>
</busconfig>
XML
busctl call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus \
    ReloadConfig >/dev/null

systemctl stop mock-fprintd.service $unit >/dev/null 2>&1 || true
systemctl reset-failed mock-fprintd.service >/dev/null 2>&1 || true
rm -rf /var/lib/dde-fprintd-bridge/*
systemd-run --quiet --unit mock-fprintd python3 -m dbusmock --system \
    net.reactivated.Fprint /net/reactivated/Fprint/Manager \
    net.reactivated.Fprint.Manager
for _ in $(seq 100); do
    busctl status net.reactivated.Fprint >/dev/null 2>&1 && break
    sleep 0.1
done
busctl call net.reactivated.Fprint /net/reactivated/Fprint/Manager \
    org.freedesktop.DBus.Mock AddTemplate 'sa{sv}' \
    "$here/dbusmock-templates/fprintd.py" 0
busctl call net.reactivated.Fprint /net/reactivated/Fprint/Manager \
    net.reactivated.Fprint.Manager.Mock AddDevice sisb "Mock reader" 5 press \
    false >/dev/null

# 1. Bus activation through the installed service and policy files.
systemctl is-active --quiet $unit && fail "$unit already running"
value=$(busctl get-property org.deepin.dde.Authenticate1 $fp $fpi DefaultDevice)
[ "$value" = 's "Mock reader"' ] || fail "DefaultDevice is $value"
systemctl is-active --quiet $unit || fail "$unit was not started by the bus"
ok "activated by the bus, DefaultDevice=$value"

# 2. The sandbox of the unit is in effect.
pid=$(systemctl show -p MainPID --value $unit)
grep -q '^CapEff:[[:space:]]*0000000000000000$' /proc/$pid/status \
    || fail "the service has capabilities: $(grep CapEff /proc/$pid/status)"
grep -q '^NoNewPrivs:[[:space:]]*1$' /proc/$pid/status \
    || fail "NoNewPrivs is not set"
[ "$(stat -c %u /proc/$pid)" = 0 ] || fail "the service is not uid 0"
ok "runs as uid 0 without capabilities, NoNewPrivs set"

# 3. A full enrollment as root (authorized by the real polkit).
python3 -I - <<'PY' || fail "enrollment as root"
import subprocess, sys, time
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

NAME = "org.deepin.dde.Authenticate1"
PATH = "/org/deepin/dde/Authenticate1/Fingerprint"
IFACE = NAME + ".Fingerprint"
DEV = "/net/reactivated/Fprint/Device/1"
bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
statuses = []
bus.signal_subscribe(NAME, IFACE, "EnrollStatus", PATH, None,
                     Gio.DBusSignalFlags.NONE,
                     lambda *a: statuses.append(a[5].unpack()))

def call(method, sig=None, *args):
    reply = bus.call_sync(NAME, PATH, IFACE, method,
                          GLib.Variant(sig, args) if sig else None, None,
                          Gio.DBusCallFlags.NONE, 10000, None)
    return reply.unpack()

def mock(method, sig, *args):
    subprocess.run(["busctl", "call", "net.reactivated.Fprint", DEV,
                    "net.reactivated.Fprint.Device.Mock", method, sig,
                    *args], check=True, stdout=subprocess.DEVNULL)

def wait(count):
    ctx = GLib.MainContext.default()
    end = time.monotonic() + 5
    while len(statuses) < count and time.monotonic() < end:
        ctx.iteration(False)
        time.sleep(0.01)
    assert len(statuses) >= count, statuses

call("Claim", "(sb)", "root", True)
call("Enroll", "(s)", "Fingerprint1")
mock("EmitEnrollStatus", "sb", "enroll-stage-passed", "false")
mock("SetEnrolledFingers", "sas", "root", "1", "right-index-finger")
mock("EmitEnrollStatus", "sb", "enroll-completed", "true")
wait(2)
assert [s[1] for s in statuses] == [2, 0], statuses
time.sleep(0.5)
assert call("ListFingers", "(s)", "root") == (["Fingerprint1"],)
print("ok: enrolled as root:", statuses)

# The methods this bridge adds get through the installed bus policy too.
assert call("ListEnrolledFingers", "(s)", "root") == (
    {"right-index-finger": "Fingerprint1"},)
assert call("GetMaxFingers") == (10,)
free = call("ListFreeFingers", "(s)", "root")[0]
assert len(free) == 9 and "right-index-finger" not in free, free
call("Claim", "(sb)", "root", True)
try:
    call("EnrollFinger", "(ss)", "right-index-finger", "Fingerprint2")
except GLib.Error as err:
    assert "already enrolled" in err.message, err.message
else:
    raise AssertionError("a used finger was accepted")
call("EnrollFinger", "(ss)", "left-thumb", "Fingerprint2")
call("StopEnroll")
time.sleep(0.5)
assert call("ListFreeFingers", "(s)", "root")[0] == free
print("ok: chose a finger as root")
PY
file=/var/lib/dde-fprintd-bridge/root.json
[ "$(stat -c '%a %U' $file)" = "600 root" ] || fail "mode of $file"
[ "$(stat -c '%a' /var/lib/dde-fprintd-bridge)" = 700 ] || fail "state dir mode"
ok "name stored in $file (600), state directory 700"

# 4. A user without an active local session is refused by the real polkit
#    (fprintd's actions are allow_any=no), and cannot name another user.
as_tester() {   # gdbus prints the error message of the service
    local method=$1
    shift
    runuser -u tester -- gdbus call --system \
        --dest org.deepin.dde.Authenticate1 --object-path $fp \
        --method $fpi.$method "$@" 2>&1 || true
}
out=$(as_tester Claim tester true)
[[ $out == *"Not authorized: net.reactivated.fprint.device.enroll"* ]] \
    || fail "Claim by tester: $out"
out=$(as_tester ListFingers tester)
[[ $out == *"Not authorized: net.reactivated.fprint.device.verify"* ]] \
    || fail "ListFingers by tester: $out"
out=$(as_tester ListFreeFingers tester)
[[ $out == *"Not authorized: net.reactivated.fprint.device.verify"* ]] \
    || fail "ListFreeFingers by tester: $out"
out=$(as_tester Claim root true)
[[ $out == *"Only the fingerprints of the calling user"* ]] \
    || fail "Claim for root by tester: $out"
out=$(as_tester DeleteAllFingers root)
[[ $out == *"Only the fingerprints of the calling user"* ]] \
    || fail "DeleteAllFingers for root by tester: $out"
out=$(as_tester ListFingers root)
[[ $out == *"Only the fingerprints of the calling user"* ]] \
    || fail "ListFingers for root by tester: $out"
[ "$(busctl call net.reactivated.Fprint $dev net.reactivated.Fprint.Device \
     ListEnrolledFingers s root)" = 'as 1 "right-index-finger"' ] \
    || fail "root's fingerprints changed"
ok "unprivileged user without a session is refused by polkit and by the user check"

# 5. What dde-system-daemon does when an account is deleted.
busctl call org.deepin.dde.Authenticate1 $fp $fpi DeleteAllFingers s root
[ ! -e $file ] || fail "$file still there"
ok "DeleteAllFingers as root"

# 6. Nothing unexpected in the journal.
if journalctl -u $unit -b --no-pager | grep -E "Traceback|unhandled|Internal error"; then
    fail "errors in the journal"
fi
ok "journal is clean"

# 7. Idle exit and reactivation.
echo "waiting for the idle exit (about a minute)..."
for _ in $(seq 90); do
    systemctl is-active --quiet $unit || break
    sleep 1
done
systemctl is-active --quiet $unit && fail "$unit did not exit when idle"
[ "$(systemctl show -p Result --value $unit)" = success ] \
    || fail "unit result: $(systemctl show -p Result --value $unit)"
value=$(busctl get-property org.deepin.dde.Authenticate1 $fp $fpi DefaultDevice)
[ "$value" = 's "Mock reader"' ] || fail "after reactivation: $value"
ok "exited when idle and was activated again"

systemd-analyze security $unit --no-pager 2>/dev/null | tail -1 || true
echo "ALL OK"
