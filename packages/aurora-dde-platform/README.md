# aurora-dde-platform

Glue between Aurora Fedora Remix (Apple Silicon) and the Deepin Desktop
Environment on the Treeland compositor. Aurora ships this kind of integration
for KDE Plasma and GNOME only. The package is `noarch` and contains
configuration, no programs. It also brings in the [themes](#themes-weak-dependencies)
of deepin.

Two binary packages come out of one spec:

| Package | Purpose |
| --- | --- |
| `aurora-dde-platform` | Login drop-ins, default shortcuts, power button default |
| `aurora-dde-platform-vulkan` | Opt-in, and no longer needed with the `treeland` of this project: lets a Treeland built against another wlroots use its Vulkan renderer |

## Files

### Login (`ddm.service`)

DDM is the display manager; it starts `treeland.service` through systemd once
it is up. Both drop-ins belong to `ddm.service`, so they take effect before the
compositor exists.

| Source | Installed as | What it does |
| --- | --- | --- |
| `10-aurora-notch.conf` | `/usr/lib/systemd/system/ddm.service.d/10-aurora-notch.conf` | Hides the display notch before the login screen, unless `aurora-control notch on` saved the opposite. Same command as Aurora's `plasmalogin.service.d/aurora-notch.conf`. Treeland has no notch support, so without it the dock and title bars end up behind the notch. |
| `10-aurora-plymouth.conf` | `/usr/lib/systemd/system/ddm.service.d/10-aurora-plymouth.conf` | `After=plymouth-quit-wait.service`: DDM waits until the boot splash has released the display. Same ordering as Aurora's `plasmalogin.service.d/aurora-gpu-ready.conf`. |

Not needed, and therefore not shipped:

* Waiting for the GPU. Aurora's `display-manager.service.d/aurora-firstboot.conf`
  already applies to DDM once it is the enabled display manager.
* An equivalent of `zz-aurora-control.conf`. It exists for older notch drop-ins
  that always hid the notch. This one honours the saved choice, and
  `aurora-control-restore.service` is ordered before `display-manager.service`.

### Default shortcuts (DConfig overrides)

DTK reads packaged overrides from
`/usr/share/dsg/configs/overrides/<appid>/<config name>/<subpath>/*.json`.
Shortcuts use appid `org.deepin.dde.keybinding`, config name
`org.deepin.shortcut` and one subpath per shortcut. Each file only sets
`hotkeys`, in Qt's portable key sequence text.

| Source | Shortcut (subpath suffix) | Default before | Default now |
| --- | --- | --- | --- |
| `dconfig-shortcut-screenshot.json` | `app.screenshot` (interactive tool) | `Ctrl+Alt+A` | `Print`, `Meta+Shift+S` |
| `dconfig-shortcut-fullscreen-screenshot.json` | `app.fullscreen-screenshot` (silent, whole screen) | `Print` | `Ctrl+Alt+A` |
| `dconfig-shortcut-toggle-multitaskview.json` | `app.toggle-multitaskview` | `Meta+S` | `Meta+S`, `Launch (A)` |

* `Meta+Shift+S` is what the screenshot key of recent Logitech keyboards sends.
* `Launch (A)` is the Mission Control key (F3) of Apple keyboards: the kernel
  reports `KEY_SCALE`, xkb maps it to `XF86LaunchA` and Qt names that key
  `Launch (A)`.

All three install as `50-aurora.json` in the directory of their shortcut.

### Power button (DConfig override)

| Source | Installed as | What it does |
| --- | --- | --- |
| `dconfig-power-button.json` | `/usr/share/dsg/configs/overrides/org.deepin.dde.daemon/org.deepin.dde.daemon.power/50-aurora-power-button.json` | `linePowerPressPowerButton` and `batteryPressPowerButton` change from 4 (show the shutdown screen) to 1 (suspend). On these Macs the power button is the Touch ID sensor. Mirrors Aurora's `powerdevilrc`. |

Aurora's low-battery brightness default has no counterpart here: DDE lowers
the brightness by a relative amount in power saving mode instead of setting an
absolute level.

### Default applications

| Source | Installed as | What it does |
| --- | --- | --- |
| `dde-mimeapps.list` | `/usr/share/applications/dde-mimeapps.list` | RPM files open in `dde-rpm-installer`, or in Discover when it is not installed. Without it the first one in alphabetical order opens them, which is the archive manager. |

Only read in a DDE session (`XDG_CURRENT_DESKTOP=DDE`). A choice of the user,
in `~/.config/mimeapps.list`, wins.

### How overrides behave

* They change defaults only. A value the user has set keeps winning, and
  resetting a setting returns to the values above.
* Files in one directory are applied in natural sort order, later files win.
  `50-` sorts after the `40-fedora-dde-*` files of `deepin-default-settings`.
* Every entry needs a `value`. DTK rejects the whole configuration if an
  override has an entry without one.
* With dtk6core 6.7.57, files under `/etc/dsg/configs/overrides` are applied
  before the ones under `/usr/share/dsg`, so a file there does not win over a
  packaged file that sets the same key. A later-sorted file in the same
  directory (for example `60-local.json`) does.
* The DConfig daemon reads the files when it loads a configuration, so a new
  default shows up after the next boot.

### Backlight permission (scriptlet)

`treeland` installs a udev rule that lets the `video` group write the panel
brightness, but the rule only matches `ACTION=="add"`. Installed on a running
system, brightness stays read-only for the compositor until a reboot. The
spec has a `%triggerin -- treeland` that replays the event when a backlight is
not group-owned by `video` yet. It does nothing in image builds or after a
normal boot.

### Themes (weak dependencies)

The DDE group of the Remix installs one global theme, `nirvana`. Deepin offers
the others in its app store, which Fedora does not have, but the Remix Copr
has them as packages. `aurora-dde-platform` recommends these, and they show up
under Personalization > Theme in the Control Center:

`deepin-desktop-theme-bloom`, `-flow`, `-hazy-color`, `-macaron`,
`-organic-glass`, `-origin`, `-square`

* They are about 270 MB to download, nearly all of it icons. The wallpapers
  are already installed, in `deepin-wallpapers`.
* They are `Recommends`, not `Requires`: any of them can be removed with
  `dnf remove`, and dnf skips one it cannot install. On 27 December 2026 that
  is `flow`, whose build needs a `deepin-desktop-theme-common` that the Remix
  Copr does not have.
* `deepin-desktop-theme-vintage` is not in the list, because its wallpapers
  are not in `deepin-wallpapers`.

### Vulkan (`aurora-dde-platform-vulkan`)

**Not needed with the packages of this project.** The `dde-wlroots` built
here, from release `.aurora2` on, carries the wlroots change that pairs the
display controller with the GPU, and `treeland` links it statically. Treeland
then creates its Vulkan renderer by itself; that is how the test machine runs,
without this subpackage. What follows applies to a Treeland built against a
wlroots without that change, such as the one of the Remix.

| Source | Installed as | What it does |
| --- | --- | --- |
| `20-aurora-render-node.conf` | `/usr/lib/systemd/system/treeland.service.d/20-aurora-render-node.conf` | Runs the helper as root before Treeland and reads the file it writes. A failing helper does not stop the compositor. |
| `render-node-env` | `/usr/libexec/aurora-dde/render-node-env` | Finds the render node of the Apple GPU in sysfs and writes `WLR_RENDER_DRM_DEVICE=/dev/dri/renderDNNN` to `/run/aurora-dde/treeland-render-node.env`. Writes nothing when there is no such node. |

The display controller and the GPU are separate DRM devices on Apple Silicon.
wlroots looks for a Vulkan device matching the display controller and finds
none, so Treeland falls back to GLES2. The variable points the renderer at the
GPU instead.

The node is looked up at each start because its number is not stable,
`/dev/dri/by-path` embeds the GPU address of one SoC, and wlroots refuses to
create a GPU renderer at all when the variable names a missing node.

Opt-in because wlroots still calls the Vulkan renderer experimental. To go
back: `dnf remove aurora-dde-platform-vulkan` and reboot.

## Replacing hand-made files

If these exist from a manual setup, delete them once the packages are
installed:

```
/etc/systemd/system/ddm.service.d/10-aurora-notch.conf
/etc/systemd/system/treeland.service.d/20-aurora-render-node.conf
```

They have the same names as the packaged drop-ins on purpose: a file in `/etc`
replaces the one in `/usr/lib` with the same name, so nothing runs twice in
the meantime.

## Building

```
rpmbuild -bb aurora-dde-platform.spec
```

with every other file of this directory in `SOURCES`.
