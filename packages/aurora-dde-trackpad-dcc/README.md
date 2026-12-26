# aurora-dde-trackpad-dcc

Force Touch click settings in the Deepin Control Center, for Apple Silicon
Macs whose trackpad clicks are played by the host. It is the counterpart of
the Force Touch section Aurora adds to the Touchpad page of Plasma's System
Settings (`plasma-desktop`, `0001-touchpad-force-touch.patch`).

The plugin adds a **Click** section to *Bluetooth and Devices → Mouse and
Touchpad → Touchpad*, between the basic settings and the gestures:

| Control | Choices | Takes effect |
| --- | --- | --- |
| Click Level | Light, Medium, Firm | At once, for every user |
| Force Click | Disabled, Info key, F13 key | When the trackpad driver is next loaded (restart); until then the row says so |

All the work is done by the helper of the
[`aurora-dde-trackpad`](../aurora-dde-trackpad) package. This package has no
privileged code, no polkit action and no state of its own.

## When the section does not show

The section is hidden until the helper has answered with a click level, and
goes away again as soon as it stops doing so. Nothing is shown, and nothing is
ever changed, when:

| Situation | What the helper says (also in the Control Center's log) |
| --- | --- |
| The trackpad firmware plays the click itself (`haptic_press` is `N`; the SPI trackpad of a 2021 16-inch MacBook Pro, J316) | `Firmware controls clicks` |
| No host-controlled Force Touch trackpad, or no `hid_magicmouse` driver | `No host-controlled Force Touch trackpad`, or a file-not-found error |
| `aurora-dde-trackpad` is not installed | the helper cannot be run |
| The helper prints something unexpected or does not finish in 10 seconds | `Unexpected helper output`, `helper did not finish` |

The Force Click row alone is hidden when the helper can report the level but
not the key (deep clicks disabled, a key set by hand, a built-in driver, a
`modprobe.d` file it did not write).

The reason is logged once per change of state, in the category
`aurora.dde.trackpad`:

```
journalctl --user -b | grep aurora.dde.trackpad
```

## How it talks to the helper

| Purpose | Command |
| --- | --- |
| Is there anything to show, and the click level | `/usr/libexec/aurora-dde-trackpad/aurora-trackpad-click` |
| Force Click key, live and saved | `.../aurora-trackpad-click --force` |
| Set the level | `/usr/bin/pkexec --disable-internal-agent .../aurora-trackpad-click light\|medium\|firm` |
| Set the key | `/usr/bin/pkexec --disable-internal-agent .../aurora-trackpad-click force-none\|force-info\|force-f13` |

* Commands run asynchronously, one at a time, so the Control Center never
  waits for them; reads are given up after 10 seconds, changes are not timed (polkit
  may be asking for a password).
* The state is read when the plugin loads, every time the Mouse and Touchpad
  pages are entered, when the Control Center window becomes active while on
  them, and after every change, successful or not. The controls always show
  what the helper reported last, never what was picked.
* Only the six literal values above can reach the helper.
* Changes are authorized by the polkit action
  `aurora-silicon-dde.trackpad.set-click` of `aurora-dde-trackpad`: an active
  local user needs no password. When pkexec refuses (status 126 or 127) or
  cannot be run the section shows "Permission denied. The click settings were
  not changed."; when the helper fails or the value read back is not the one
  asked for, "Could not save the click setting. The current value is shown."
  The message goes away on the next successful change or when the page is
  entered again.

## Differences from Aurora's Plasma page

* Plasma's Force Click control binds the key to KWin's Overview shortcut.
  Here the control picks the key the deep press sends (what
  `aurora-dde-trackpad force` does) and leaves the binding to *Keyboard →
  Shortcuts*. `F13` is an ordinary key for the shortcut service; `Info` is
  `XF86Info`, which Treeland only delivers with the Info key patch.
* No "Silent Click": the helper carried by `aurora-dde-trackpad`
  (`aurora-platform@8139624`) has no such setting.

## How it is hooked into the Control Center

It is an ordinary out-of-tree plugin, built against `dde-control-center-devel`
(`find_package(DdeControlCenter)`, `dcc_install_plugin`), the same way
`dde-network-core` ships the network page. Nothing in `dde-control-center` is
patched.

* `qml/AuroraTrackpad.qml` is the module object the loader wants, named after
  the plugin. It has no parent, so it never shows.
* `qml/AuroraTrackpadMain.qml` declares the items with
  `parentName: "MouseAndTouchpad/Touchpad"`: the Control Center resolves
  parents by name across plugins, whatever the load order. Weights 42 and 44
  put them between `TouchpadGroup` (40) and `Gesture` (50) of the mouse plugin
  of 6.3.2. Should a later Control Center rename the Touchpad page, the items
  simply stay unattached and invisible.
* `src/trackpadclick.*` is the backend, exported to QML as `dccData`
  (`DCC_FACTORY_CLASS`). It depends on QtCore only.
* `misc/configs/auroratrackpad/` lists the item paths, so the Control Center's
  per-item `visible`/`disable` DConfig applies to them as to built-in items.

## Files

| Installed as | What it is |
| --- | --- |
| `/usr/lib64/dde-control-center/plugins_v1.1/auroraTrackpad/auroraTrackpad.so` | Backend |
| `.../auroraTrackpad/libauroraTrackpad_qml.so`, `qmldir` | QML module |
| `/usr/share/dde-control-center/translations/v1.1/auroraTrackpad_pt_BR.qm` | Brazilian Portuguese |
| `/usr/share/dsg/configs/org.deepin.dde.control-center/auroratrackpad/org.deepin.dde.control-center.modulepaths.json` | Item paths for DConfig |

A running Control Center keeps its plugins: after installing, removing or
updating this package, quit it (`dde-control-center` stays in the background
after its window is closed) or log out.

## Building

```
make dist            # or tar the directory as aurora-dde-trackpad-dcc-0.1.0/
rpmbuild -bb aurora-dde-trackpad-dcc.spec
```

By hand:

```
cmake -B build -GNinja -DCMAKE_INSTALL_PREFIX=/usr
cmake --build build
ctest --test-dir build --output-on-failure
```

`-DTRACKPAD_HELPER=` and `-DTRACKPAD_PKEXEC=` change the two paths compiled
in. There is no run-time override.

## Tests

* `tests/tst_trackpadclick.cpp` (run by `ctest` and in `%check`): the backend
  against `tests/fake-helper` and `tests/fake-pkexec`, which have the command
  line, output and exit statuses of the real ones. Host-controlled trackpad
  with every level and every live/saved key, every change, firmware-controlled
  trackpad, no trackpad, missing helper, missing pkexec, polkit refusal and
  dismissal, a helper that fails to write, hangs or prints garbage, a trackpad
  that goes away during a change, queued changes, values that must never
  reach the helper.
* `tests/integration/run-in-container.sh`: the plugin inside the real Control
  Center on Xvfb, with `tests/integration/mock-inputdevices.py` standing in
  for the input device service so that the Touchpad page exists. It clicks
  through the controls, checks what reached the helper and takes a screenshot
  of every step. It overwrites `/usr/bin/pkexec`, so it refuses to run outside
  a container.

Neither can tell whether a click really feels different: that needs a Mac
whose trackpad clicks are host-controlled (`aurora-dde-trackpad status` prints
a click level).

## License

GPL-3.0-or-later, like the Control Center it is loaded into. The helper it
runs is a separate program under GPL-2.0-only.
