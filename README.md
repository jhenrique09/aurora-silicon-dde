# Aurora Silicon DDE

The Deepin Desktop Environment (DDE), with the Treeland compositor, on Apple
Silicon Macs running the [Aurora Fedora Remix](https://github.com/aurora-silicon).

Two projects do the heavy lifting:

| Layer | Who maintains it | What it provides |
|---|---|---|
| Apple hardware | [aurora-silicon](https://github.com/aurora-silicon) | Kernel, Mesa, firmware, audio, installer, package repository |
| DDE on Fedora | [Fedora Remix DDE](https://github.com/Fedora-Remix-DDE) (Copr `mozixun/Fedora-DDE-Remix`) | About a hundred DDE packages, built for aarch64 |
| The difference | this repository | Fixes to DDE for this hardware, and the packages that glue the two together |

Aurora integrates the hardware with KDE Plasma and GNOME. This repository
does the same work for DDE. It is a thin layer: it carries only the packages
that had to change and a few new ones, and takes everything else from the two
repositories above.

This is a personal project. It is not part of, nor endorsed by, Aurora,
Fedora Remix DDE or Deepin.

## Status

Everything here was developed and tested on one machine: a MacBook Pro with
an M1 Max, Fedora 45, the Treeland session. Nothing was tried on another Mac,
and nothing was built for x86_64.

| Area | State on that machine |
|---|---|
| Internal panel brightness | Works: slider, brightness keys, power saving, with a perceptual curve |
| Night light | Works on the internal panel, through the color matrix of the CRTC |
| Ambient white point | Works with `aurora-dde-whitepoint`. Turned on and off from the command line; there is no switch in the Control Center |
| Speakers and internal microphone | Work, listed and selectable in the Control Center |
| Notch | Hidden by default; `aurora-control notch on` and `off` take effect in the running session |
| Touch ID | Enrollment in the Control Center, `sudo`, polkit dialogs and the lock screen. The login screen asks for the password only |
| Displays | Main screen selector, Identify and readable monitor names in the Control Center |
| Screen recorder | Works, encoded in software. The video stutters a little; not looked into |
| System monitor | Sensors page (temperatures, fan speeds, power) and CPU temperature. GPU usage is missing: the kernel driver does not report it for this GPU firmware |
| Keyboard | Mission Control key opens the multitasking view; screenshot keys |
| Vulkan renderer | In use, turned on by hand with a drop-in for `treeland.service` that names the render node of the GPU. `aurora-dde-platform-vulkan` does the same and looks the node up at every start; it was built and not installed |
| Force Touch trackpad settings | Packages installed. This Mac has a trackpad the settings do not apply to, so the page stays hidden and only that was checked |
| Camera in Firefox | Fixed by the rebuilt `aurora-camera-denoise`. On the test machine the fixed script is in use as a user override; the package itself was built and not installed |

There is no installer image and no package repository yet. See
[docs/install.md](docs/install.md) for what installing it takes today.

## Packages

Every package is in `packages/<name>/`, with its spec, the files the spec
names and a README.

### Changed DDE packages

Each one keeps the spec of the Remix, with these changes only:

- `Patch` and `Source` lines for the files next to the spec. They are URLs of
  the `main` branch of this repository, because the Copr downloads them from
  the URL in the spec. The patches and sources of the Remix are still
  downloaded from the Remix.
- A `.auroraN` suffix on `Release`, so that dnf prefers the package to the
  one of the Remix Copr with the same version.
- What a patch needs to build: a `BuildRequires`, a `%check`.

The patches are described in the README of each package.

| Package | Release | What it fixes | Sent upstream |
|---|---|---|---|
| [treeland](packages/treeland/README.md) | `0.12.6-4.20261226gitd8e57fe.aurora7` | Brightness of the internal panel (backlight, no gamma LUT), perceptual brightness curve, square corners on popups shown again, Info key, lines around the cursor on a second output, night light through the CRTC color matrix, fingerprint on the lock screen, notch switch in a running session, ambient white point | Part of the brightness fix: [linuxdeepin/treeland#1919](https://github.com/linuxdeepin/treeland/pull/1919). Mode lists: [#1920](https://github.com/linuxdeepin/treeland/pull/1920) |
| [dde-wlroots](packages/dde-wlroots/README.md) | `0.20.2-16.20261225git48a2276.aurora3` | CRTC color matrix, Vulkan renderer when the display device has no render node, mode lists that change at run time | Mode lists: [Fedora-Remix-DDE/dde-wlroots-enhanced#1](https://github.com/Fedora-Remix-DDE/dde-wlroots-enhanced/pull/1), [linuxdeepin/dde-wlroots#14](https://github.com/linuxdeepin/dde-wlroots/pull/14). Three patches are backports of wlroots commits |
| [ddm](packages/ddm/README.md) | `0.5.0-20.aurora1` | Fingerprint or password on the Treeland lock screen | Not yet |
| [dde-control-center](packages/dde-control-center/README.md) | `6.3.2-2.aurora9` | Main Screen selector, Identify labels, readable monitor names, fingerprint enrollment on Treeland | [linuxdeepin/dde-control-center#3802](https://github.com/linuxdeepin/dde-control-center/pull/3802), [#3803](https://github.com/linuxdeepin/dde-control-center/pull/3803) |
| [dde-daemon](packages/dde-daemon/README.md) | `6.3.2-1.aurora5` | Speakers and internal microphone behind a PipeWire filter chain | First patch: [linuxdeepin/dde-daemon#1368](https://github.com/linuxdeepin/dde-daemon/pull/1368) |
| [dde-polkit-agent](packages/dde-polkit-agent/README.md) | `6.0.25-3.aurora1` | Fingerprint reader messages in the authentication dialog | Not yet |
| [dde-services](packages/dde-services/README.md) | `6.3.2-0.1.20261225gitfa9f2bf.aurora1` | Brightness keys and power saving brightness on Treeland | [linuxdeepin/dde-services#260](https://github.com/linuxdeepin/dde-services/pull/260), [Fedora-Remix-DDE/Deepin-Desktop-Environment#3](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment/pull/3) |
| [deepin-screen-recorder](packages/deepin-screen-recorder/README.md) | `6.7.4-4.aurora2` | Recording on Treeland: start from the dock, encoder without libx264, stop from the dock timer, system audio | [Fedora-Remix-DDE/Deepin-Desktop-Environment#3](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment/pull/3). One patch is an upstream backport |
| [deepin-system-monitor](packages/deepin-system-monitor/README.md) | `6.5.53-1.aurora1` | Sensors page and CPU temperature | Not yet |
| [deepin-terminal](packages/deepin-terminal/README.md) | `6.5.43-3` | Color schemes missing from the package (spec only) | [Fedora-Remix-DDE/Deepin-Desktop-Environment#2](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment/pull/2) |

Most of these fixes are not specific to Apple hardware. A package leaves
this repository when the Remix or Deepin ships its changes.

### A package of the Aurora repository

`aurora-camera-denoise` is not a DDE package. It comes from the Aurora
repository, and it is here because the browser problems below also happen in
a DDE session and are not in an Aurora release yet. The spec is the one of
[aurora-silicon/fedora-aurora](https://github.com/aurora-silicon/fedora-aurora)
at release 19, plus the patches.

| Package | Release | What it fixes | Sent upstream |
|---|---|---|---|
| [aurora-camera-denoise](packages/aurora-camera-denoise/README.md) | `0.1.0-19.aurora1` | Firefox crashes when it opens the camera on WirePlumber 0.5.19, and lists a second camera, "Camera denoise input", while the camera is in use | [aurora-silicon/camera-denoise#52](https://github.com/aurora-silicon/camera-denoise/pull/52), [#54](https://github.com/aurora-silicon/camera-denoise/pull/54) |

Drop the package when Aurora ships both changes; until then, redo it on top
of each new Aurora release.

### New packages

Packages that neither Aurora nor the Remix has. Each directory holds the
whole source next to the spec. The three that are built from a tarball also
carry it, written with fixed timestamps from the same files, because the
Copr needs a URL to download.

| Package | Version | What it is |
|---|---|---|
| [dde-fprintd-bridge](packages/dde-fprintd-bridge/README.md) | `0.4.0-1` | The fingerprint service the accounts page of `dde-control-center` talks to, on top of fprintd. Without it the fingerprint page stays hidden |
| [aurora-dde-whitepoint](packages/aurora-dde-whitepoint/README.md) | `0.1.0-1` | Follows the ambient light sensor and sets the white point of the screens through the protocol added to `treeland` |
| [aurora-dde-platform](packages/aurora-dde-platform/README.md) | `0.1.0-1` | Apple Silicon configuration for DDE on Aurora: notch and boot splash for ddm, default shortcuts, power button. Has the `vulkan` subpackage |
| [aurora-dde-trackpad](packages/aurora-dde-trackpad/README.md) | `0.1.0-1` | Click settings of the Force Touch trackpad, with Aurora's helper |
| [aurora-dde-trackpad-dcc](packages/aurora-dde-trackpad-dcc/README.md) | `0.1.0-1` | The same settings in the Touchpad page of `dde-control-center` |

`aurora-dde-platform` and `aurora-dde-trackpad` require `aurora-platform`,
and `aurora-dde-trackpad-dcc` requires `aurora-dde-trackpad`, so these three
only install on a system with the Aurora repository.

## Building

The specs are written for [Copr](https://copr.fedorainfracloud.org), the way
the Remix builds its own: `copr-cli build <project> <URL of the spec>`. The
Copr downloads every `Source` and `Patch` from the URL in the spec.

[`scripts/copr-build-all.sh`](scripts/copr-build-all.sh) creates a project in
your Copr account and submits all the packages in dependency order:

- `treeland` needs the `ddm` and `dde-wlroots` of this repository in the
  buildroot, so those two are built first.
- `aurora-dde-trackpad-dcc` builds against `dde-control-center`.

The script has not been run against the Copr yet. Every package was built
for Fedora 45 on aarch64 from these same files with `rpmbuild` in a
container, and those builds are the ones in use.

## License

The specs derive from
[Fedora-Remix-DDE/Deepin-Desktop-Environment](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment)
and are under the same license, GPL-3.0; see [LICENSE](LICENSE). Each patch
is under the license of the project it changes. Each new package states its
own license in its directory and in its spec.
