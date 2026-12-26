# aurora-dde-trackpad

Click settings for the built-in Force Touch trackpad of Apple Silicon Macs,
for systems without GNOME Settings or Plasma.

Aurora's helper is independent of any desktop, but Aurora only ships it inside
its `gnome-control-center` and `plasma-desktop` packages. This package carries
the same helper with its own polkit action, restore unit, udev rule and a
command line front end.

## Usage

```
aurora-dde-trackpad                  # same as "status"
aurora-dde-trackpad status --json
aurora-dde-trackpad level            # print the click level
aurora-dde-trackpad level firm       # light | medium | firm
aurora-dde-trackpad force            # print the Force Click key
aurora-dde-trackpad force f13        # none | info | f13
```

* The settings are kernel module parameters: they apply to every user.
* Reading needs no privileges. Changing goes through `pkexec`; an active local
  user is authorized without a password. Over SSH, run the command as root.
* The click level changes at once. The Force Click key is fixed when the
  driver loads, so a new key is used from the next boot.
* Exit status: 0 success, 1 unavailable or failed, 2 wrong arguments.

On Macs whose trackpad firmware plays the click itself (`haptic_press` is `N`;
seen on the SPI trackpad of a 2021 16-inch MacBook Pro, J316), every command
reports `Firmware controls clicks` and nothing can be changed.

## Files

| Source | Installed as | What it is |
| --- | --- | --- |
| `aurora-trackpad-click` | `/usr/libexec/aurora-dde-trackpad/aurora-trackpad-click` | The privileged helper. Aurora's file, unmodified (`aurora-platform`, `trackpad/aurora-trackpad-click`; the spec pins the commit and the checksum). GPL-2.0-only. |
| `aurora-dde-trackpad` | `/usr/bin/aurora-dde-trackpad` | Command line front end. Reads through the helper, writes through `pkexec`. |
| `aurora-silicon-dde.trackpad.policy` | `/usr/share/polkit-1/actions/aurora-silicon-dde.trackpad.policy` | polkit action `aurora-silicon-dde.trackpad.set-click`, bound to the helper path. |
| `67-aurora-dde-trackpad.rules` | `/usr/lib/udev/rules.d/67-aurora-dde-trackpad.rules` | Replays the saved click level when the trackpad or its actuator binds. |
| `aurora-dde-trackpad-restore.service` | `/usr/lib/systemd/system/aurora-dde-trackpad-restore.service`, enabled by a static symlink in `multi-user.target.wants` | Replays the saved click level at boot. |
| `test_cli.py` | not installed | Tests of the front end against a synthetic trackpad; run in `%check`. |
| `LICENSE` | license directory | GPL-2.0 text. |

State, shared with Aurora's own copies of the helper and left in place when
the package is removed:

| Path | Content |
| --- | --- |
| `/var/lib/aurora-trackpad/level` | Saved click level |
| `/etc/modprobe.d/90-aurora-trackpad.conf` | Saved Force Click key |

## Coexistence with Aurora's packages

No file of this package has the path of a file in Aurora's
`gnome-control-center` (`/usr/libexec/aurora-trackpad-click`,
`org.aurorasilicon.trackpad.policy`, `65-aurora-trackpad-level.rules`,
`aurora-trackpad-restore.service`) or `plasma-desktop`
(`/usr/libexec/aurora-plasma-trackpad/`,
`org.aurorasilicon.plasma.trackpad.policy`, `66-aurora-plasma-trackpad.rules`,
`aurora-plasma-trackpad.service`). Only the state directory is shared, with the
same owner and mode. When several copies are installed, each replays the same
saved level at boot, which is harmless.

## For a Control Center plugin

A settings page needs nothing but the helper:

| Need | Command |
| --- | --- |
| Is there anything to show, and the click level | `/usr/libexec/aurora-dde-trackpad/aurora-trackpad-click` (exit status 0 and `light`, `medium` or `firm`) |
| Force Click key, live and saved | `.../aurora-trackpad-click --force` (two names; a non-zero status means hide the control) |
| Set the level | `pkexec --disable-internal-agent .../aurora-trackpad-click light\|medium\|firm` |
| Set the key | `pkexec --disable-internal-agent .../aurora-trackpad-click force-none\|force-info\|force-f13` |

Read again after every change, including a cancelled one. Hide a control when
its read fails. `aurora-dde-trackpad status --json` gives the same information
in one call.

A Force Click only does something in the desktop if the key it sends is bound
to an action. `info` is `KEY_INFO` (`XF86Info`), which Qt 6.12 does not map to
a key, so Treeland cannot bind it without a patch. `f13` is an ordinary
function key for the shortcut service.

## Building

```
rpmbuild -bb aurora-dde-trackpad.spec
```

with every other file of this directory in `SOURCES`.
