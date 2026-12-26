# dde-fprintd-bridge

Fingerprint enrollment for the Deepin Control Center on systems that use
[fprintd](https://fprint.freedesktop.org/).

The Control Center (`dde-control-center`, accounts module, "Biometric
Authentication") talks to `org.deepin.dde.Authenticate1` on the system bus.
That name belongs to `deepin-authenticate`, a proprietary service.  This
bridge owns the name instead and implements the part of the API the Control
Center uses for fingerprints, forwarding it to `net.reactivated.Fprint`.

It does **not** authenticate anyone and offers no verify operation.
Fingerprint authentication stays where the distribution put it: `pam_fprintd`.

## What is implemented

| Object | Member | Behaviour |
|---|---|---|
| `/org/deepin/dde/Authenticate1/Fingerprint` | `DefaultDevice` (property, `s`) | Name of fprintd's default reader, empty without one |
| | `Claim(s username, b claimed)` | Authorizes the caller and claims the reader in fprintd, or releases it |
| | `Enroll(s finger)` | Starts enrolling under the given name, into the first free finger; returns once started |
| | `EnrollFinger(s finger, s name)` | The same for a given fprintd finger; **addition of this bridge**, see below |
| | `ListFreeFingers(s username)` → `as` | fprintd fingers nothing is enrolled for; **addition of this bridge** |
| | `ListEnrolledFingers(s username)` → `a{ss}` | fprintd finger → name of the enrolled fingerprints; **addition of this bridge** |
| | `GetMaxFingers()` → `i` | How many fingerprints fit in the reader; **addition of this bridge** |
| | `StopEnroll()` | Stops a running enrollment and releases the reader |
| | `ListFingers(s username)` → `as` | Names of the enrolled fingerprints |
| | `DeleteFinger(s username, s finger)` | Deletes one fingerprint (needs the claim) |
| | `DeleteAllFingers(s username)` | Deletes every fingerprint of a user |
| | `RenameFinger(s username, s finger, s newName)` | Renames a fingerprint |
| | `EnrollStatus(s id, i code, s msg)` (signal) | Enrollment progress, see below |
| | `Touch(s id, b pressed)` (signal) | Declared for clients that connect to it; never emitted |
| `/org/deepin/dde/Authenticate1/CharaManger` | `DriverInfo` (property, `s`) | Always `[]`: no face or iris driver |
| | `List`, `EnrollStop` | Empty answers |
| | `EnrollStart`, `Delete`, `Rename` | `org.freedesktop.DBus.Error.NotSupported` |
| `/org/deepin/dde/Authenticate1` | `FrameworkState`, `SupportedFlags` (properties, `i`) | Always `0` (framework unavailable), so that anything that would log in or unlock through deepin-authenticate keeps using PAM |
| | `ResetLimits(s username)` | Accepted, does nothing |

Not implemented, on purpose: `Verify`, `StopVerify`, `SetDefaultDevice`,
`Devices`, `Authenticate`, `GetLimits`, and the `Face`, `UKey` and `Passkey`
objects.

### Enrollment status

`EnrollStatus` uses the codes the Control Center expects.  They are mapped
from fprintd's `EnrollStatus(result, done)`:

| fprintd result | code | msg (JSON) |
|---|---|---|
| `enroll-completed` | 0 completed | |
| `enroll-stage-passed` | 2 stage passed | `{"progress": 1..99}` from `num-enroll-stages` |
| `enroll-retry-scan` | 3 retry | `{"subcode": 8}` |
| `enroll-too-fast` | 3 retry | `{"subcode": 1}` |
| `enroll-swipe-too-short` | 3 retry | `{"subcode": 5}` |
| `enroll-finger-not-centered` | 3 retry | `{"subcode": 6}` |
| `enroll-remove-and-retry` | 3 retry | `{"subcode": 7}` |
| `enroll-failed` | 1 failed | |
| `enroll-unknown-error`, unknown final results | 1 failed | `{"subcode": 1}` |
| `enroll-duplicate` | 1 failed | `{"subcode": 2}` |
| `enroll-data-full` | 1 failed | `{"subcode": 4}` |
| `enroll-disconnected` | 4 disconnected | |

Code 4 is also sent when a running enrollment is stopped by `StopEnroll`,
by the inactivity timeout, or because fprintd or the bridge went away.

### Fingerprint names

fprintd knows ten fixed fingers; the Control Center uses free names
("Fingerprint1", or what the user types).  The bridge keeps a map from
fprintd finger to name per user in `/var/lib/dde-fprintd-bridge/<user>.json`.
A fingerprint
enrolled by other means (`fprintd-enroll`, another desktop) is listed under
its fprintd name, such as `right-index-finger`, and can be renamed or
deleted like the others.  The files hold names only, no biometric data.

### Choosing the finger

`Enroll` of the Deepin API has no way to say which finger is on the sensor;
its argument, although called "finger", is the free name.  The bridge then
takes the first free fprintd finger, starting with `right-index-finger`.
Recognition does not depend on it, but `pam_fprintd` names the finger in its
prompt, which is wrong unless the guess was right.

Three methods let a client do better:

- `ListFreeFingers(username)` returns the free fingers by their fprintd
  names (`left-thumb`, `right-ring-finger`...).  The first one is what
  `Enroll` would take.  Without a reader it fails with
  `net.reactivated.Fprint.Error.NoSuchDevice`; an empty list means that all
  ten are enrolled.
- `EnrollFinger(finger, name)` enrolls that finger under a free name and
  otherwise behaves like `Enroll`: claim first, same `EnrollStatus` signals.
  A finger that is already enrolled, by whatever means, is refused with
  `org.freedesktop.DBus.Error.InvalidArgs`, because fprintd would silently
  replace its print.  So are unknown fingers and names in use.

- `ListEnrolledFingers(username)` returns what `ListFingers` lists together
  with the finger each name belongs to, so that a client can show it.
- `GetMaxFingers()` returns how many fingerprints fit in the reader, so that a
  client can stop offering more.  fprintd does not tell; the bridge knows it
  for Touch ID on Apple Silicon (three, for all Linux accounts together) and
  answers ten, one per finger, for any other reader.  It is advice only: the
  reader itself refuses the print that does not fit, with `enroll-data-full`.

They are separate methods, rather than a finger encoded in the argument of
`Enroll`, so that no free name gets a second meaning and so that a client can
tell what it is talking to: a service without them, such as bridge 0.1.0,
answers `UnknownMethod`, where it would have taken an encoded finger for a
name.
Clients that only know `Enroll`, such as the released Control Center, work as
before.  In dde-control-center the selector comes with
`aurora-0006-authentication-let-the-user-choose-the-finger-to-enroll.patch`,
and the finger in the list of fingerprints with
`aurora-0008-authentication-show-the-finger-of-each-fingerprint.patch`.
The limit is respected with
`aurora-0010-authentication-respect-how-many-fingerprints-fit.patch`.

The finger of an existing fingerprint cannot be changed, since fprintd stores
the print under it: delete the fingerprint and enroll it again.

## Security

The bridge runs as root, because only root may tell fprintd which user to
act for.  fprintd and polkit therefore authorize whatever the bridge asks,
and the bridge makes the checks fprintd would have made on the real caller:

- The caller is identified by the bus.  It can only act on its own user
  name.  Exception: uid 0 may list, or delete all, fingerprints of any user
  (`dde-system-daemon` does the latter when an account is removed).
- `Claim(user, true)` asks polkit, for the calling bus name and with user
  interaction allowed, for `net.reactivated.fprint.device.enroll`: fprintd's
  own action for enrolling and deleting, so its policy applies unchanged.
  `DeleteAllFingers` asks for the same.
- `Enroll`, `EnrollFinger`, `StopEnroll` and `DeleteFinger` only work for the
  connection that holds the claim.  There is one claim at a time.  It ends when that
  connection leaves the bus, when the enrollment finishes or is stopped,
  after 120 seconds without activity, and when the bridge stops.
- `ListFingers`, `ListFreeFingers`, `ListEnrolledFingers` and `RenameFinger`
  ask for
  `net.reactivated.fprint.device.verify` without interaction, as fprintd
  does for listing.
- `EnrollStatus` is sent to the claiming connection only.  Status signals
  are accepted from the owner of `net.reactivated.Fprint` only.
- If polkit cannot be reached, the answer is no.
- The systemd unit drops every capability and confines the service to the
  system bus and its state directory.

## Running

Installed, the service is started by the bus on the first call and exits
after a minute without requests:

    busctl --system get-property org.deepin.dde.Authenticate1 \
        /org/deepin/dde/Authenticate1/Fingerprint \
        org.deepin.dde.Authenticate1.Fingerprint DefaultDevice
    journalctl -u dde-fprintd-bridge

For testing, it can serve a private bus without root while using another
bus for fprintd:

    dde-fprintd-bridge --bus "$ADDRESS" --fprintd-bus system --no-polkit \
        --state-dir /tmp/names

`--no-polkit` skips the authorization checks and is refused for root.

## Tests

    make check

runs `tests/test_bridge.py`: the bridge on a private bus against
python-dbusmock services for fprintd (the template from the fprintd sources,
`tests/dbusmock-templates/fprintd.py`, LGPL-3.0-or-later) and polkit.  It
needs `python3-dbusmock`, `python3-gobject` and `dbus-daemon`; no reader and
no root, although the tests with a second user only run as root.

`tests/test_dcc_client.py` runs the fingerprint classes of
dde-control-center, built straight from its source tree by
`tests/dcc-client`, against the bridge.  Two trees matter: the released one,
as the client that only knows `Enroll`, and the one with the patches above.
From the latter `dcc-finger-dialog` is built as well: the real enroll dialog
(`AddFingerDialog.qml`) in an offscreen window, driven with mouse and
keyboard events.

    for tree in released patched; do
        cmake -S tests/dcc-client -B /tmp/dcc-$tree \
            -DDCC_SOURCE_DIR=/path/to/$tree/dde-control-center-6.3.2
        cmake --build /tmp/dcc-$tree
    done
    cd tests && DCC_CLIENT=/tmp/dcc-released/dcc-fingerprint-client \
        DCC_CLIENT_NEW=/tmp/dcc-patched/dcc-fingerprint-client \
        DCC_DIALOG=/tmp/dcc-patched/dcc-finger-dialog \
        OLD_BRIDGE=/path/to/dde-fprintd-bridge-0.1.0/dde-fprintd-bridge \
        python3 test_dcc_client.py

Each variable is optional; the tests that need a missing one are skipped.
`OLD_BRIDGE` checks the patched client against a service without the choice.

`tests/host-readonly-check.sh` starts the bridge as the current user on a
private bus against the real fprintd and prints the reader and the enrolled
fingerprints.  It claims and changes nothing.
