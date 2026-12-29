<p align="center">
  <a href="https://copr.fedorainfracloud.org/coprs/jhenrique09/aurora-silicon-dde/"><img alt="Copr: treeland build" src="https://copr.fedorainfracloud.org/coprs/jhenrique09/aurora-silicon-dde/package/treeland/status_image/last_build.png"></a>
  <a href="LICENSE"><img alt="License: GPL-3.0" src="https://img.shields.io/badge/license-GPL--3.0-blue"></a>
  <img alt="Platform: Apple Silicon" src="https://img.shields.io/badge/platform-Apple%20Silicon-black?logo=apple">
  <img alt="Fedora 45, aarch64" src="https://img.shields.io/badge/Fedora-45%20aarch64-51a2da?logo=fedora">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#what-works">What works</a> ·
  <a href="#packages">Packages</a> ·
  <a href="docs/README.md">Documentation</a> ·
  <a href="CONTRIBUTING.md">Contributing</a> ·
  <a href="SUPPORT.md">Help</a>
</p>

# Aurora Silicon DDE

The **Deepin Desktop Environment** (DDE), with the Treeland compositor, on
Apple Silicon Macs running the [Aurora Fedora Remix](https://github.com/aurora-silicon):
the fixes DDE needs on this hardware, and the packages that tie it to Aurora,
ready to install from a Copr.

> [!WARNING]
> **One machine.** Everything here was developed and tested on a single
> MacBook Pro 16-inch with an M1 Max, on Fedora 45, as of 26 December 2026.
> It is the desktop in daily use there. Nothing was tried on another Mac, and
> two steps of the install guides, removing KDE and the clean install, have
> not been run on hardware yet. This is a personal project: it is not part
> of, nor endorsed by, Aurora, Fedora Remix DDE, Deepin or Apple.

Two projects do the heavy lifting, and this one is the thin layer between
them:

| Layer | Who maintains it | What it provides |
| --- | --- | --- |
| Apple hardware | [aurora-silicon](https://github.com/aurora-silicon) | Kernel, Mesa, firmware, audio, installer, package repository |
| DDE on Fedora | [Fedora Remix DDE](https://github.com/Fedora-Remix-DDE) (Copr `mozixun/Fedora-DDE-Remix`) | About a hundred DDE packages, built for aarch64 |
| The difference | this repository (Copr [`jhenrique09/aurora-silicon-dde`](https://copr.fedorainfracloud.org/coprs/jhenrique09/aurora-silicon-dde/)) | Fixes to DDE for this hardware, and the packages that glue the two together |

Aurora integrates the hardware with KDE Plasma and GNOME. This repository
does the same work for DDE. It carries only the packages that had to change
and a few new ones, and takes everything else from the two projects above.

## What works

On the test machine, in the Treeland session:

| Area | State on that machine |
|---|---|
| Internal panel brightness | Works: slider, brightness keys, power saving, with a perceptual curve |
| Night light | Works on the internal panel, through the color matrix of the CRTC |
| Ambient white point | Works with `aurora-dde-whitepoint`. Off by default: `aurora-dde-whitepoint enable` turns it on. There is no switch in the Control Center |
| Speakers and internal microphone | Work, listed and selectable in the Control Center |
| Notch | Hidden by default; `aurora-control notch on` and `off` take effect in the running session |
| Touch ID | Enrollment in the Control Center, `sudo`, polkit dialogs and the lock screen. The login screen asks for the password only, on purpose: a session that a fingerprint started could not unlock the keyring. Since `ddm` `.aurora4` and `treeland` `.aurora11` the lock screen has the limits of macOS. Unlocking with a finger works with them on the test machine, also after 34 minutes locked with the screen off; the limits themselves were checked in a container |
| Displays | Main screen selector, Identify and readable monitor names in the Control Center |
| About page | The Control Center shows the name, edition, logo and site of Aurora, from `os-release`, and "Treeland (Wayland)" as the display server |
| Themes | Six more themes of Deepin come with `aurora-dde-platform`. The "More Wallpapers" button, which opens the app store of Deepin, is hidden where there is no such store |
| Screen recorder | Works, encoded in software. Recordings are smooth since `.aurora3` |
| System monitor | Sensors page (temperatures, fan speeds, power) and CPU temperature. GPU usage is missing: the kernel driver does not report it for this GPU firmware ([aurora-silicon/linux#8620](https://github.com/aurora-silicon/linux/issues/8620)) |
| Keyboard | Mission Control key opens the multitasking view; screenshot keys |
| Vulkan renderer | In use. With the `dde-wlroots` of this repository Treeland finds the GPU by itself; the drop-in for `treeland.service` that named the render node was removed and is not needed anymore. `aurora-dde-platform-vulkan`, which looks the node up at every start, was built and not installed |
| Force Touch trackpad settings | Packages installed. This Mac has a trackpad the settings do not apply to, so the page stays hidden and only that was checked |
| Camera in Firefox | Fixed by the rebuilt `aurora-camera-denoise`, which is installed |

What does not, yet:

- **There is no installer image.** DDE goes on top of an Aurora image, by
  hand, as the guides below describe.
- **The ambient white point has no switch in the Control Center.** It is
  off by default, and turned on and off from the command line:
  `aurora-dde-whitepoint enable`, `aurora-dde-whitepoint disable`.
- **GPU usage is missing from the System Monitor**, because the kernel driver
  does not report it for this GPU firmware. That is
  [aurora-silicon/linux#8620](https://github.com/aurora-silicon/linux/issues/8620); the kernel
  changes for it are [#8622](https://github.com/aurora-silicon/linux/pull/8622), which is merged, and
  [#8638](https://github.com/aurora-silicon/linux/pull/8638) and [#8639](https://github.com/aurora-silicon/linux/pull/8639), which are open.
- **The Force Touch settings were not exercised.** The test Mac has a
  trackpad they do not apply to, so only the hidden page was checked.

## Install

You need an Apple Silicon Mac with Aurora Fedora Remix 45. The packages come
built from two Coprs, so there is nothing to compile:

```bash
sudo dnf copr enable mozixun/Fedora-DDE-Remix        # DDE for Fedora
sudo dnf copr enable jhenrique09/aurora-silicon-dde  # this project

sudo dnf install dde-desktop-comps
sudo dnf group install dde-desktop
sudo dnf install aurora-dde-platform aurora-dde-whitepoint
```

`aurora-dde-platform` also brings the themes of Deepin that the group leaves
out, about 270 MB to download. They are weak dependencies: remove the ones
you do not want.

That is the middle of the install, not all of it. Pick the guide for where
you start from; each one has the steps before and after, what to check, and
the way back:

| Guide | Start from | Tried on a Mac |
| --- | --- | --- |
| [Install over the KDE image, then remove KDE](docs/INSTALL_OVER_KDE.md) | An installed Aurora with KDE Plasma. DDE goes in next to it, and Plasma comes out once DDE works | Yes, up to the removal of KDE, which was only simulated |
| [Clean install on the Fedora minimal profile](docs/INSTALL_MINIMAL.md) | The Aurora installer, profile Fedora minimal: no desktop at all | No. The packages were installed in a container |

[docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) covers what both share:
how the three repositories fit together, the first login, Touch ID, updates,
what to do when the desktop does not come up, and how to remove it all.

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
| [treeland](packages/treeland/README.md) | `0.12.6-4.20261226gitd8e57fe.aurora21` | Brightness of the internal panel (backlight, no gamma LUT), perceptual brightness curve, square corners on popups shown again, Info key, lines around the cursor on a second output, the dock that vanished with a high window opacity, selections lost in Zed with fcitx5, menus that opened on the screen next to a maximized window, a crash when an application updates a cursor that is no longer shown, tooltips behind the panel of hidden tray icons, the version out of line with the logo on the login and lock screens, and the logo of Deepin there on a remix with a logo of its own, night light through the CRTC color matrix, fingerprint on the lock screen, notch switch in a running session, ambient white point, the cursor in screenshots that did not ask for it, new windows of Firefox, Thunderbird and other GTK 3 applications that opened tiny (tested in a container, not on the machine yet) | Part of the brightness fix: [linuxdeepin/treeland#1919](https://github.com/linuxdeepin/treeland/pull/1919). Mode lists: [#1920](https://github.com/linuxdeepin/treeland/pull/1920) |
| [dde-wlroots](packages/dde-wlroots/README.md) | `0.20.2-16.20261225git48a2276.aurora5` | CRTC color matrix, Vulkan renderer when the display device has no render node, mode lists that change at run time, captures without the cursor on outputs that have no cursor plane | Mode lists: [Fedora-Remix-DDE/dde-wlroots-enhanced#1](https://github.com/Fedora-Remix-DDE/dde-wlroots-enhanced/pull/1), [linuxdeepin/dde-wlroots#14](https://github.com/linuxdeepin/dde-wlroots/pull/14). Vulkan renderer: [linuxdeepin/dde-wlroots#15](https://github.com/linuxdeepin/dde-wlroots/pull/15). Three patches are backports of wlroots commits |
| [ddm](packages/ddm/README.md) | `0.5.0-20.aurora4` | Fingerprint or password on the Treeland lock screen, with the limits of macOS | Not yet |
| [dde-control-center](packages/dde-control-center/README.md) | `6.3.2-2.aurora12` | Main Screen selector, Identify labels, readable monitor names, fingerprint enrollment on Treeland, the name, logo and site of the remix and "Treeland (Wayland)" on the About page, no "More Wallpapers" button without the app store it opens | [linuxdeepin/dde-control-center#3802](https://github.com/linuxdeepin/dde-control-center/pull/3802), [#3803](https://github.com/linuxdeepin/dde-control-center/pull/3803), [#3805](https://github.com/linuxdeepin/dde-control-center/pull/3805) |
| [dde-daemon](packages/dde-daemon/README.md) | `6.3.2-1.aurora5` | Speakers and internal microphone behind a PipeWire filter chain | First patch: [linuxdeepin/dde-daemon#1368](https://github.com/linuxdeepin/dde-daemon/pull/1368) |
| [dde-polkit-agent](packages/dde-polkit-agent/README.md) | `6.0.25-3.aurora1` | Fingerprint reader messages in the authentication dialog | Not yet |
| [dde-shell](packages/dde-shell/README.md) | `6.3.2-3.aurora4` | The dock reports where tray icons are, for `dde-tray-loader`; window titles that were blurred with a fractional scale (`.aurora3` and `.aurora4` are not tested on the machine yet) | Tray icons: [linuxdeepin/dde-shell#2051](https://github.com/linuxdeepin/dde-shell/pull/2051) |
| [dde-tray-loader](packages/dde-tray-loader/README.md) | `6.3.2-2.aurora3` | Menus that X11 applications such as Pangolin draw themselves open next to the tray icon (`.aurora3`, the version of the pull request after its review, is not tested on the machine yet) | [linuxdeepin/dde-tray-loader#612](https://github.com/linuxdeepin/dde-tray-loader/pull/612) |
| [dde-services](packages/dde-services/README.md) | `6.3.2-0.1.20261225gitfa9f2bf.aurora1` | Brightness keys and power saving brightness on Treeland | Merged: [linuxdeepin/dde-services#260](https://github.com/linuxdeepin/dde-services/pull/260). Open: [Fedora-Remix-DDE/Deepin-Desktop-Environment#3](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment/pull/3) |
| [deepin-screen-recorder](packages/deepin-screen-recorder/README.md) | `6.7.4-4.aurora5` | Recording on Treeland: start from the dock, encoder without libx264, stop from the dock timer, system audio, frames read back through the GPU; no stray lines around the magnifier and the tool buttons at fractional scales | [Fedora-Remix-DDE/Deepin-Desktop-Environment#3](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment/pull/3) for the first four patches, [linuxdeepin/deepin-screen-recorder#1130](https://github.com/linuxdeepin/deepin-screen-recorder/pull/1130) for the fifth. The sixth not yet. One patch is an upstream backport |
| [deepin-system-monitor](packages/deepin-system-monitor/README.md) | `6.5.53-1.aurora5` | Sensors page, CPU temperature and a GPU usage graph | Not yet |
| [dde-account-faces](packages/dde-account-faces/README.md) | `1.0.19-1.aurora1` | The default avatar missing from the package, which left an empty frame on the login and lock screens (spec only) | Not yet |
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
whole source next to the spec, except for `dde-rpm-installer`, which has a
repository of its own. The three that are built from a tarball also
carry it, written with fixed timestamps from the same files, because the
Copr needs a URL to download.

| Package | Version | What it is |
|---|---|---|
| [dde-fprintd-bridge](packages/dde-fprintd-bridge/README.md) | `0.4.0-1` | The fingerprint service the accounts page of `dde-control-center` talks to, on top of fprintd. Without it the fingerprint page stays hidden |
| [aurora-dde-whitepoint](packages/aurora-dde-whitepoint/README.md) | `0.2.0-1` | Follows the ambient light sensor and sets the white point of the screens through the protocol added to `treeland`. Off until `aurora-dde-whitepoint enable` |
| [dde-rpm-installer](packages/dde-rpm-installer/README.md) | `0.1.1-1` | Opens `.rpm` files with a double click: shows what a package is and who signed it, then installs or removes it. A [fork](https://github.com/jhenrique09/dde-rpm-installer) of `deepin-deb-installer`. |
| [aurora-dde-platform](packages/aurora-dde-platform/README.md) | `0.1.0-4` | Apple Silicon configuration for DDE on Aurora: notch and boot splash for ddm, default shortcuts, power button, the program that opens `.rpm` files. Recommends the themes of Deepin and `dde-rpm-installer`. Has the `vulkan` subpackage |
| [aurora-dde-trackpad](packages/aurora-dde-trackpad/README.md) | `0.1.0-1` | Click settings of the Force Touch trackpad, with Aurora's helper |
| [aurora-dde-trackpad-dcc](packages/aurora-dde-trackpad-dcc/README.md) | `0.1.0-1` | The same settings in the Touchpad page of `dde-control-center` |

`aurora-dde-platform` and `aurora-dde-trackpad` require `aurora-platform`,
and `aurora-dde-trackpad-dcc` requires `aurora-dde-trackpad`, so these three
only install on a system with the Aurora repository.

## Building

Nobody needs to build anything to install: the Copr above has every package.
To build your own, the specs are written for [Copr](https://copr.fedorainfracloud.org),
the way the Remix builds its own, and
[`scripts/copr-build-all.sh`](scripts/copr-build-all.sh) creates a project in
your account and submits all the packages in dependency order.
[docs/BUILDING.md](docs/BUILDING.md) has the details.

```bash
scripts/copr-build-all.sh    # needs podman and a Copr API token
tools/check.py               # the checks every change must pass
```

## Repository

| Path | Contents |
| --- | --- |
| `packages/<name>/` | One directory per package: the spec, the patches and the other files the spec names, and a README that explains each patch |
| `scripts/copr-build-all.sh` | Creates a Copr project and submits every package, in dependency order |
| `tools/check.py` | The checks every change must pass: each spec and its files agree, and the patches are well formed |
| `docs/` | The install guides, getting started, and how to build |
| `.github/` | The issue and pull request templates |

## Documentation

[`docs/README.md`](docs/README.md) is the index. The shortest path through it:

- [Getting started](docs/GETTING_STARTED.md): the repositories, the first
  login, Touch ID, updates, problems, removal.
- [Install over the KDE image](docs/INSTALL_OVER_KDE.md) and
  [clean install on Fedora minimal](docs/INSTALL_MINIMAL.md): the two ways in.
- [Building](docs/BUILDING.md): the specs, the Copr, and a local build.
- The README of each package, linked from the tables above: what every patch
  does and why.

## Community

- **Questions and problems**: [issues](https://github.com/jhenrique09/aurora-silicon-dde/issues/new/choose).
  [SUPPORT.md](SUPPORT.md) says which problem belongs here and which belongs
  to Aurora, the Remix or Deepin.
- **Code**: [CONTRIBUTING.md](CONTRIBUTING.md) explains the layout of a
  package, the checks, and how a pull request is reviewed.
- **Security problems**: privately, as [SECURITY.md](SECURITY.md) says.

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).

## License

The specs derive from
[Fedora-Remix-DDE/Deepin-Desktop-Environment](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment)
and are under the same license, GPL-3.0; see [LICENSE](LICENSE). Each patch
is under the license of the project it changes. Each new package states its
own license in its directory and in its spec. The project comes with no
warranty.
