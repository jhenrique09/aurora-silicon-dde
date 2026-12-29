# Documentation

Start with [Getting started](GETTING_STARTED.md). The
[README](../README.md) at the top of the repository says what works.

## Installing and using

| Document | Contents |
| --- | --- |
| [Getting started](GETTING_STARTED.md) | What has been tested, what you need, the two ways in, how the three repositories fit together, the first login, Touch ID, optional packages, updates, what to do when the desktop does not come up, removal |
| [Install over the KDE image, then remove KDE](INSTALL_OVER_KDE.md) | From an installed Aurora with KDE Plasma: DDE next to Plasma, the switch of the display manager, and the removal of KDE with what stays and why |
| [Clean install on the Fedora minimal profile](INSTALL_MINIMAL.md) | From the Aurora installer with no desktop: network from the console, the packages, the graphical boot |

## Building and changing

| Document | Contents |
| --- | --- |
| [Building](BUILDING.md) | How a package is put together, the build order, a Copr project of your own, a local build, the checks |
| [Contributing](../CONTRIBUTING.md) | What a change needs, where a fix belongs, commits and pull requests |

## The packages

Each package has a README next to its spec, with the list of its patches,
what each one fixes, and where it was sent. The tables in the
[README](../README.md#packages) link them all.

| Kind | Packages |
| --- | --- |
| Changed DDE packages | [treeland](../packages/treeland/README.md), [dde-wlroots](../packages/dde-wlroots/README.md), [ddm](../packages/ddm/README.md), [dde-control-center](../packages/dde-control-center/README.md), [dde-daemon](../packages/dde-daemon/README.md), [dde-polkit-agent](../packages/dde-polkit-agent/README.md), [dde-shell](../packages/dde-shell/README.md), [dde-tray-loader](../packages/dde-tray-loader/README.md), [dde-services](../packages/dde-services/README.md), [deepin-screen-recorder](../packages/deepin-screen-recorder/README.md), [deepin-system-monitor](../packages/deepin-system-monitor/README.md), [dde-account-faces](../packages/dde-account-faces/README.md), [deepin-terminal](../packages/deepin-terminal/README.md) |
| A package of Aurora, rebuilt | [aurora-camera-denoise](../packages/aurora-camera-denoise/README.md) |
| New packages | [dde-fprintd-bridge](../packages/dde-fprintd-bridge/README.md), [dde-rpm-installer](../packages/dde-rpm-installer/README.md), [aurora-dde-whitepoint](../packages/aurora-dde-whitepoint/README.md), [aurora-dde-platform](../packages/aurora-dde-platform/README.md), [aurora-dde-trackpad](../packages/aurora-dde-trackpad/README.md), [aurora-dde-trackpad-dcc](../packages/aurora-dde-trackpad-dcc/README.md) |

## Help and policies

| Document | Contents |
| --- | --- |
| [Getting help](../SUPPORT.md) | Where each kind of problem goes: here, Aurora, the Remix, or Deepin |
| [Security](../SECURITY.md) | What the packages add to a system, and how to report a vulnerability privately |
| [Code of conduct](../CODE_OF_CONDUCT.md) | The Contributor Covenant |
