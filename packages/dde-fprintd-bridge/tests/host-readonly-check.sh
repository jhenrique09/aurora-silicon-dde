#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Read-only check of dde-fprintd-bridge against the real fprintd of this
# machine, without root and without installing anything.
#
# The bridge is started as the current user on a private bus created here
# and talks to fprintd on the system bus.  Only the reader and the list of
# enrolled fingerprints are queried: nothing is claimed, enrolled, renamed
# or deleted.  polkit is skipped on the bridge side (it cannot vouch for
# peers of a private bus); fprintd still applies its own policy to the
# current user.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
bridge=${BRIDGE:-$here/../dde-fprintd-bridge}
work=$(mktemp -d)
bridge_pid=
bus_pid=
cleanup() {
    [ -n "$bridge_pid" ] && kill "$bridge_pid" 2>/dev/null || true
    [ -n "$bus_pid" ] && kill "$bus_pid" 2>/dev/null || true
    rm -rf "$work"
}
trap cleanup EXIT

exec 3< <(dbus-daemon --session --nofork --print-address=1 --print-pid=1 \
              --address="unix:path=$work/bus")
read -r address <&3
read -r bus_pid <&3

python3 -I "$bridge" --bus "$address" --fprintd-bus system --no-polkit \
    --state-dir "$work/state" --idle-timeout 0 --debug 2>"$work/log" &
bridge_pid=$!

call() {
    gdbus call --address "$address" --dest org.deepin.dde.Authenticate1 \
        --timeout 10 "$@"
}
for _ in $(seq 50); do
    call --object-path /org/deepin/dde/Authenticate1 \
        --method org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1 && break
    sleep 0.1
done

fp=/org/deepin/dde/Authenticate1/Fingerprint
echo "DefaultDevice: $(call --object-path $fp \
    --method org.freedesktop.DBus.Properties.Get \
    org.deepin.dde.Authenticate1.Fingerprint DefaultDevice)"
echo "ListFingers:   $(call --object-path $fp \
    --method org.deepin.dde.Authenticate1.Fingerprint.ListFingers '')"
echo "Enrolled:      $(call --object-path $fp \
    --method org.deepin.dde.Authenticate1.Fingerprint.ListEnrolledFingers '')"
echo "Max. fingers:  $(call --object-path $fp \
    --method org.deepin.dde.Authenticate1.Fingerprint.GetMaxFingers)"
echo "Free fingers:  $(call --object-path $fp \
    --method org.deepin.dde.Authenticate1.Fingerprint.ListFreeFingers '')"
echo "DriverInfo:    $(call \
    --object-path /org/deepin/dde/Authenticate1/CharaManger \
    --method org.freedesktop.DBus.Properties.Get \
    org.deepin.dde.Authenticate1.CharaManger DriverInfo)"
echo "--- bridge log"
cat "$work/log"
