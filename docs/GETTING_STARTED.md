# Getting started

How to get the Deepin Desktop Environment running on an Apple Silicon Mac
with the Aurora Fedora Remix, what to check after the first login, and how to
update and remove it.

## Status

Current as of 26 December 2026. Everything was developed and tested on one
machine, a MacBook Pro 16-inch with an M1 Max, on Aurora Fedora Remix 45.

What has been run on that Mac:

- DDE from the Remix installed on top of the KDE image, next to Plasma, with
  ddm as the display manager. It is the desktop in daily use there.
- Every package of this project, installed from RPMs built from the specs
  and patches in [`packages/`](../packages). The
  [README](../README.md#what-works) lists what works with them.

What has been checked without that Mac:

- The [Copr](https://copr.fedorainfracloud.org/coprs/jhenrique09/aurora-silicon-dde/)
  built all 16 packages for Fedora 45 on aarch64, from the same specs and
  patches, with the same versions as the RPMs in use.
- In a Fedora 45 container with the Aurora repository and both Coprs enabled,
  the DDE group installed without a conflict, and dnf took every changed
  package from this project. A container starts no desktop.
- The removal of KDE was resolved with `dnf --assumeno` against the package
  database of the test machine.

What has not been done, on any Mac:

- Installing the packages from the Copr instead of from local RPMs.
- Removing KDE after the switch.
- The clean install on the Fedora minimal profile.
- Any Mac other than that one. The fixes do not name the model, but nothing
  else was tried.

Each guide says, step by step, which of these it stands on.

## What you need

- An Apple Silicon Mac that the [Aurora Fedora Remix](https://github.com/aurora-silicon)
  supports, with Fedora 45. The Copr builds for `fedora-45-aarch64` only.
- A network connection and 1 to 2 GB to download.
- No Fedora account, and nothing to compile: the packages come built from the
  Copr. [Building](BUILDING.md) is for those who want their own builds.

## Choose a path

| | [Over the KDE image](INSTALL_OVER_KDE.md) | [Clean, on Fedora minimal](INSTALL_MINIMAL.md) |
| --- | --- | --- |
| Start from | An installed Aurora with KDE Plasma | The Aurora installer on macOS, profile Fedora minimal |
| Your data and settings | Stay | A new install |
| If DDE does not start | Plasma is still there until you remove it | A text console and SSH |
| KDE on the disk afterwards | Discover, Breeze and the KDE libraries, which the DDE group installs. [Discover can go](#removing-discover) | The same three, nothing else |
| Tried on a Mac | Up to the removal of KDE | No |

The first is the safer one today. The second is the cleaner one, and the
shape a DDE image of Aurora would have.

## The repositories

Three package repositories work together, and their priorities decide which
build of a package dnf installs. A lower number wins, whatever the versions.

| Repository | Priority | What comes from it |
| --- | --- | --- |
| Aurora (`aurora`), set up by the Aurora image | 1 | Kernel, Mesa, firmware, sound, and Aurora's builds of Fedora packages such as `pipewire`, `upower` and `fprintd` |
| This project (`jhenrique09/aurora-silicon-dde`) | 50 | The DDE packages that had to change, with `.auroraN` in the release, and the packages only this project has |
| Fedora Remix DDE (`mozixun/Fedora-DDE-Remix`) | 99, the default | The rest of DDE, about a hundred packages |
| Fedora (`fedora`, `updates`) | 99 | Everything else |

```bash
sudo dnf copr enable mozixun/Fedora-DDE-Remix
sudo dnf copr enable jhenrique09/aurora-silicon-dde
```

Two consequences:

- A changed package stays at the build of this project even when the Remix
  publishes a newer one that does not have the fixes yet. It moves on when
  this project rebuilds it, or leaves this project because the fixes reached
  the Remix or Deepin.
- A package that Aurora also has comes from Aurora, even when this project
  has a newer build. That matters for one package only,
  [`aurora-camera-denoise`](#optional-packages).

## The first login

At the ddm login screen, log in with your password. The session is DDE on the
Treeland compositor.

A new default, such as a keyboard shortcut from `aurora-dde-platform`, shows
up after the first boot that follows the install, because the configuration
daemon of DDE reads the defaults when it starts.

What to check, and where:

| Check | How |
| --- | --- |
| Brightness of the built-in display | The brightness keys, and the slider in the Control Center, under Display |
| Sound | Control Center, Sound: the speakers and the built-in microphone are listed and selectable. Play something |
| Notch | The dock and the title bars stay below it. `cat /sys/class/drm/card*-eDP-*/notch` prints `hidden` |
| Night light | Control Center, Display. It works on the built-in display through the colour matrix of the CRTC |
| A second display | Control Center, Display: the monitors have readable names, Identify labels them, and the main screen can be chosen |
| Mission Control key (F3) | Opens the multitasking view |
| Screenshot | Print, or Super+Shift+S, opens the screenshot tool |
| Power button | A press suspends the Mac, as on Aurora's Plasma. The button is the Touch ID sensor |
| Screen recorder | Starts from the dock and from the tray; stop it from the timer in the dock |

## Touch ID

1. Fingerprints must be allowed to authenticate. The KDE image has this on;
   the minimal profile needs it switched on:

   ```bash
   authselect current                          # lists with-fingerprint when on
   sudo authselect enable-feature with-fingerprint
   ```

2. Enrol a finger in the Control Center, under Accounts: in the login
   methods of your account, add a fingerprint. Choose the finger on the
   drawing of the hands; the reader holds three fingerprints for all
   accounts together.

3. Use it:

   | Where | Fingerprint |
   | --- | --- |
   | `sudo` in a terminal | Yes |
   | Authentication dialogs (polkit) | Yes |
   | The lock screen | Yes, or the password |
   | The login screen after a boot | No, the password only |

   The lock screen asks for the password, as macOS does, after five fingers
   that do not match, after 48 hours without an unlock, and after 156 hours
   without the password when no fingerprint was used in the last 4.

The fingerprint page needs `dde-fprintd-bridge`, which the Control Center of
this project recommends and dnf therefore installs with it. Without it the
page stays hidden: `rpm -q dde-fprintd-bridge`.

## Settings that are not in the Control Center

| Setting | Command |
| --- | --- |
| Show or hide the notch area | `aurora-control notch on`, `aurora-control notch off`. Takes effect in the running session |
| Ambient white point | Off by default. `aurora-dde-whitepoint enable` turns it on, `aurora-dde-whitepoint disable` off, and `aurora-dde-whitepoint status` shows what it is doing |

## Themes

The DDE group installs one theme, `nirvana`. Deepin has the others in its app
store, which Fedora does not have, so `aurora-dde-platform` recommends the
packages of the Remix Copr instead. An install brings `bloom`, `hazy-color`,
`macaron`, `organic-glass`, `origin` and `square`, about 270 MB to download,
and they are under Personalization > Theme in the Control Center.

- **To leave them out**, install with
  `sudo dnf install --setopt=install_weak_deps=False aurora-dde-platform`.
- **To remove one later:** `sudo dnf remove deepin-desktop-theme-bloom`.
- `flow` is recommended too, but dnf skips it as of 27 December 2026: its
  build needs a `deepin-desktop-theme-common` that the Remix Copr does not
  have.

The wallpapers of these themes come with the group, in `deepin-wallpapers`.
Your own pictures go in Personalization > Wallpaper > My pictures.

## Removing Discover

The DDE group installs Discover, the software centre of KDE. Nothing in DDE
needs it, so it can be removed:

```bash
sudo dnf remove plasma-discover
```

On the test machine this took 22 packages: Discover, its backends, and
libraries that nothing else used.

- **What you lose** is the only graphical way to look for programs and to
  install updates. That leaves `sudo dnf upgrade` and `flatpak update` in a
  terminal.
- `.rpm` files you downloaded still open, in `dde-rpm-installer`.
- A normal upgrade does not bring it back. `sudo dnf group install
  dde-desktop` can.
- **To have it again:** `sudo dnf install plasma-discover
  plasma-discover-flatpak plasma-discover-packagekit`.

## Optional packages

| Package | Install it when |
| --- | --- |
| `aurora-dde-trackpad`, `aurora-dde-trackpad-dcc` | The Mac has a Force Touch trackpad whose click Aurora's helper can configure. They add its settings to the Touchpad page of the Control Center; on other trackpads the page stays hidden |
| `aurora-dde-platform-vulkan` | Almost never. With the wlroots of this project Treeland finds the GPU for its Vulkan renderer by itself; this package looks the render node up at every start instead, for a Treeland built against another wlroots |
| `aurora-camera-denoise` | The camera is used in a browser. See below |

`aurora-camera-denoise` is a package of Aurora that this project rebuilds
with two fixes that are not in an Aurora release yet: Firefox closing when it
opens the camera, and a second camera, "Camera denoise input", in its list.
Neither is caused by DDE. Aurora installs the package, and because the
Aurora repository has priority 1, a normal upgrade never replaces it with
this build. Name the repository of this project to upgrade it:

```bash
sudo dnf upgrade \
  --repo 'copr:copr.fedorainfracloud.org:jhenrique09:aurora-silicon-dde' \
  aurora-camera-denoise
rpm -q aurora-camera-denoise    # the release ends in .aurora1
```

`dnf install` in place of `dnf upgrade` answers that the package is already
installed and does nothing. Log out and in again afterwards.

Later upgrades leave this build alone until the Aurora repository has a newer
release of the package, which then replaces it. `dnf distro-sync` goes back
to Aurora's build at once. The command was run in a Fedora 45 container with
the Aurora repository; on the test machine the same build was installed from
a local RPM, and Firefox opens the camera with it.

## Updating

```bash
sudo dnf upgrade --refresh
```

The Remix builds often, so look at what the upgrade brings before you
confirm it. If it reports a conflict or skips packages because of one of the
packages of this project, the Remix has moved ahead of a patched build:
please [report it](../SUPPORT.md), and wait for the rebuild.

The specs of this project change the packages of the Remix as little as
possible, and each fix is sent to where it belongs (the
[README](../README.md#packages) links every pull request). A package leaves
this project when its fixes ship in the Remix or in Deepin, and from then on
the upgrade takes it from the Remix again.

## If the desktop does not come up

1. Switch to a text console: Ctrl+Alt+F3 (on the Mac's keyboard,
   Ctrl+Option+fn+F3), or come in through SSH.
2. See what failed:

   ```bash
   journalctl -b -u ddm -u treeland -u dde-seatd --no-pager | tail -50
   ```

3. Look for SELinux denials: `sudo ausearch -m avc -ts boot`.
4. Restart the login screen once: `sudo systemctl restart ddm`.
5. Get out of the way of the problem:
   - with Plasma still installed, give it the login screen back:
     `sudo systemctl disable ddm && sudo systemctl enable plasmalogin`, then
     reboot;
   - without Plasma, boot to the text console:
     `sudo systemctl set-default multi-user.target`, then reboot.

A black built-in display with a working external one, right after a boot,
was seen once on the test machine and once on the same Mac under Plasma; a
reboot brought it back both times. It is not known to be a DDE problem.

When you report a problem, attach the output of step 2 and of
`rpm -q treeland ddm dde-control-center dde-daemon dde-services`.

## Removing it

Neither of these was tried on a Mac.

**Back to the builds of the Remix**, keeping DDE: disable this project and
let dnf bring every package to the version of the enabled repositories.

```bash
sudo dnf remove 'aurora-dde-*' dde-fprintd-bridge
sudo dnf copr disable jhenrique09/aurora-silicon-dde
sudo dnf distro-sync
```

Expect what this project fixes to stop working: the brightness of the
built-in display, the speakers in the Control Center, the fingerprint page,
the notch.

**Removing DDE.** Hand the login screen to another desktop first, or the next
boot ends at a text console:

```bash
sudo systemctl disable ddm
sudo systemctl enable plasmalogin        # if Plasma is installed
```

Then remove the packages by name. `dnf group remove dde-desktop` is not
enough: against the package database of the test machine it left most of DDE
installed.

```bash
sudo dnf remove 'dde-*' 'deepin-*' 'dtk*' 'treeland*' 'ddm*' 'aurora-dde-*'
sudo dnf copr remove jhenrique09/aurora-silicon-dde
sudo dnf copr remove mozixun/Fedora-DDE-Remix
```

Resolved against that database, the first command removes 139 packages, none
of them from the Aurora repository or from another package group. Read the
list before you confirm it.
