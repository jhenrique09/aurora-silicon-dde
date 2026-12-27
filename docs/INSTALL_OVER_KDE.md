# Install over the KDE image, then remove KDE

This turns an Aurora Fedora Remix 45 system installed from the **KDE** image
into a DDE system: DDE goes in next to Plasma, you check that it works, and
only then Plasma comes out. Until the last step you can go back to Plasma by
switching the display manager.

For an empty system, without KDE at any point, see
[the clean install](INSTALL_MINIMAL.md). What both paths share (the
repositories, the first login, Touch ID, updates, problems) is in
[Getting started](GETTING_STARTED.md).

## Status

Current as of 26 December 2026, on one machine: a MacBook Pro 16-inch with an
M1 Max.

| Step | State |
| --- | --- |
| DDE from the Remix on top of the KDE image, with Plasma still installed | Done on the test machine, and in daily use |
| The packages of this project | In use on the test machine, installed from RPMs built from the same specs and patches. The builds of the Copr have the same versions and were installed in a Fedora 45 container, not on the Mac |
| Switching the display manager to ddm | Done on the test machine |
| Removing KDE | **Not done.** Resolved with `dnf --assumeno` on the test machine, with the command of step 5 as it is written: 498 packages go, none of them from the two Coprs, from a package group other than the KDE ones, or installed by hand |

Expect to be the first to run the last step on real hardware. Read what dnf
lists before you confirm it, and report what happens.

## What you need

- An Apple Silicon Mac running Aurora Fedora Remix 45 from the KDE image, up
  to date: `sudo dnf upgrade --refresh`, then reboot if the kernel changed.
- A network connection, and about 1 GB to download.
- A copy of what you cannot lose. Nothing here touches `/home`, but a desktop
  swap is a good moment to have one.
- A second way in, for the reboot of step 3. Either is enough:
  - a text console: Ctrl+Alt+F3 (on the Mac's keyboard, Ctrl+Option+fn+F3);
  - SSH from another machine: `sudo systemctl enable --now sshd`.

## 1. Enable the repositories

```bash
sudo dnf copr enable mozixun/Fedora-DDE-Remix
sudo dnf copr enable jhenrique09/aurora-silicon-dde
```

The first is the Copr of the Fedora Remix DDE, with about a hundred DDE
packages. The second is this project: the packages of the Remix that had to
change for this hardware, and a few new ones. It has a higher priority than
the Remix, so a package that exists in both comes from here.
[Getting started](GETTING_STARTED.md#the-repositories) explains the
priorities.

## 2. Install DDE

```bash
sudo dnf install dde-desktop-comps
sudo dnf group install dde-desktop
sudo dnf install aurora-dde-platform aurora-dde-whitepoint
```

- With dnf5 the command is `group install`; the `groupinstall` on the page of
  the Remix Copr does not exist.
- **If dnf lists removals, replacements or downgrades, answer no** and look at
  them first. On the test machine the group of the Remix was 279 new
  packages and nothing else.
- `aurora-dde-platform` hides the notch for ddm and sets the keyboard
  shortcuts and the power button for this hardware. It also brings
  [more themes](GETTING_STARTED.md#themes). `aurora-dde-whitepoint`
  makes the white point follow the ambient light once it is turned on
  (`aurora-dde-whitepoint enable`; it is off by default). `dde-fprintd-bridge`,
  which the fingerprint page of the Control Center needs, comes with the
  Control Center of this project.
- Optional packages are listed in
  [Getting started](GETTING_STARTED.md#optional-packages).

Check that the changed packages came from this project. Each has `.aurora` in
its release:

```bash
rpm -q treeland ddm dde-control-center dde-daemon dde-services dde-polkit-agent
```

## 3. Switch the display manager

Installing DDE does not change who shows the login screen: Plasma Login keeps
it. Hand it to ddm and reboot:

```bash
sudo systemctl disable plasmalogin
sudo systemctl enable ddm
sudo reboot
```

Log in at the ddm screen with your password. The session is DDE on the
Treeland compositor.

If the screen stays black or the login does not accept you, go to the text
console (Ctrl+Alt+F3) or in through SSH, and give the login screen back to
Plasma:

```bash
sudo systemctl disable ddm
sudo systemctl enable plasmalogin
sudo reboot
```

Then see [If the desktop does not come up](GETTING_STARTED.md#if-the-desktop-does-not-come-up).

## 4. Use it before you remove anything

Plasma is your way back, so keep it until DDE has done what you need for a
day or two. [The first login](GETTING_STARTED.md#the-first-login) lists what
to check: brightness, sound, the notch, Touch ID, an external display, sleep.

From here on nothing of Plasma is needed for DDE to run. The next step is
optional: both desktops can stay installed, at the cost of about 2 GB and of
Plasma's applications showing up in the DDE launcher.

## 5. Remove KDE

Do this from the DDE session or from a text console, never from a Plasma
session, and only with ddm as the display manager:

```bash
readlink /etc/systemd/system/display-manager.service   # must end in ddm.service
```

### What goes and what stays

The command below names the packages of the four KDE groups the image
installs (`kde-desktop`, `kde-apps`, `kde-media`, `kde-pim`): the Plasma
shell, KWin, Plasma Login, and the KDE applications. dnf adds every package
that only they needed.

It does **not** remove the groups themselves with `dnf group remove` or
`dnf environment remove`. On the test machine the first left Plasma, KWin and
Dolphin installed, and the second also took packages of the base system that
the KDE environment lists, among them `fprintd-pam`, which `sudo` with Touch
ID needs, and `dnf5-plugins`, which provides `dnf copr`.

Some KDE software stays, on purpose:

| Stays | Why |
| --- | --- |
| Discover (`plasma-discover` and its backends) | The DDE group of the Remix installs it as the software centre. [It can be removed too](GETTING_STARTED.md#removing-discover), if you do not want one |
| The Breeze style and icon theme (`plasma-breeze`, `breeze-icon-theme`) | In the DDE group as well: Qt applications that are not DTK ones use them |
| KDE Frameworks libraries (`kf6-*`, `kf5-*`) | Discover, Breeze and the Qt 5 integration of DDE link against them |
| `fedora-release-kde-desktop` | It is the release package of the system, not a KDE program |

Left alone because they are not KDE software, although the KDE group brought
them: `toolbox` (and with it `podman`), `firewall-config`, `abrt-desktop`,
`PackageKit-command-not-found`, `fedora-workstation-repositories`,
`fedora-flathub-remote`, `samba-usershares`.

### Keep what you use

dnf removes dependencies that nothing needs anymore, and some of them are
tools you may be using without having installed them yourself. On the test
machine the list had `git-core` (KWrite brought it), `lm_sensors`,
`vulkan-tools`, `ddcutil`, `i2c-tools`, `openssh-askpass`, and the static
Noto Sans, Noto Serif and Hack fonts. Mark what you want to keep as installed
by you, before the removal:

```bash
sudo dnf mark user git-core
```

To keep a KDE application, Okular or Konsole for example, delete its name
from the command. Its libraries then stay too.

### The protection of plasma-desktop

Aurora lists `plasma-desktop` among the protected packages of dnf
(`/etc/dnf/protected.d/aurora-desktop.conf`, from `aurora-release`), so that
nobody ends up without a desktop by accident. A plain `dnf remove` therefore
stops with:

```
The operation would result in removing the following protected packages: plasma-desktop
```

With DDE as the desktop, removing it is the point. The first line below
reads the list of protected packages in force and takes `plasma-desktop`, and
nothing else, out of it; the second hands that list to this one command.
Every other protection (`sudo`, `systemd`, the boot loader,
`aurora-platform-core`) stays, and no file is changed.

### The command

```bash
keep=$(dnf --dump-main-config | sed -n 's/^protected_packages = //p' | tr ',' '\n' |
  grep -v -e '^glob:' -e '^plasma-desktop$' -e '^$' | sort -u | paste -sd, -)

sudo dnf remove --setopt="protected_packages=,$keep" \
  plasma-desktop plasma-workspace plasma-workspace-wallpapers plasma-desktop-doc \
  plasma-login-manager kcm-plasmalogin kde-settings-plasmalogin plasma-setup \
  plasma-welcome kwin kscreen kscreenlocker polkit-kde aurorae \
  kde-gtk-config kde-settings-pulseaudio kdeplasma-addons kmenuedit \
  khelpcenter kinfocenter kde-inotify-survey kdebugsettings kjournald \
  plasma-drkonqi plasma-discover-notifier pam-kwallet kwalletmanager5 \
  ksshaskpass signon-kwallet-extension kaccounts-providers kunifiedpush \
  plasma-nm plasma-nm-l2tp plasma-nm-openconnect plasma-nm-openswan \
  plasma-nm-openvpn plasma-nm-pptp plasma-pa plasma-print-manager \
  plasma-systemmonitor plasma-thunderbolt plasma-vault plasma-disks \
  bluedevil colord-kde kdnssd kde-connect krdp krfb krdc \
  xwaylandvideobridge kdenetwork-filesharing phonon-qt6-backend-vlc \
  dolphin konsole ark kwrite kfind kcalc kcharselect filelight \
  kde-partitionmanager kdialog keditbookmarks kio-admin kio-gdrive \
  kf6-baloo-file audiocd-kio ffmpegthumbs kdegraphics-thumbnailers \
  spectacle krusader kleopatra kmouth qrca \
  okular gwenview kolourpaint skanpage digikam kamera kamoso \
  elisa-player dragon k3b ktorrent neochat kmahjongg kmines kpat \
  kmail kontact korganizer kaddressbook akregator \
  akonadi-server akonadi-server-mysql
```

A name that is not installed is skipped. Before you answer yes, read the
summary:

- **Nothing but removals.** No installs, upgrades or downgrades.
- **No package of DDE.** Nothing whose name starts with `dde-`, `deepin-`,
  `dtk` or `treeland`, and no `ddm`. To check the whole list, answer no,
  then run the `dnf remove` again without `sudo` and with `--assumeno` after
  `remove`, piped through `grep -E '^ (dde|deepin|dtk|treeland|ddm)'`. It
  needs no root, removes nothing, and must print nothing.
- **No package of the hardware.** No `kernel-aurora`, `mesa-aurora-*`,
  `aurora-platform`, `aurora-audio`, `pipewire`, `wireplumber`,
  `NetworkManager` or `fprintd`. The Aurora builds of `kwin`,
  `plasma-desktop`, `plasma-login-manager`, `kinfocenter`, `kpipewire` and
  `ksystemstats` do go: they are Aurora's hardware integration for Plasma,
  and this project is that integration for DDE.
- **About 500 packages and 2 GB**, on an image that was not changed
  otherwise. A much longer list means something else depends on what is
  being removed; answer no and find out what.

Reboot afterwards and log in again.

### What is left in your home directory

Plasma and its applications keep their settings under `~/.config` and
`~/.local/share`. dnf never touches them, and they do no harm. They are also
what a Plasma reinstalled later would start from.

## Going back to Plasma

Not tried. The groups can be installed again, and the login screen handed
back:

```bash
sudo dnf group install kde-desktop kde-apps kde-media kde-pim
sudo systemctl disable ddm
sudo systemctl enable plasmalogin
sudo reboot
```

DDE stays installed next to it. [Removing DDE](GETTING_STARTED.md#removing-it)
says how to take it out.
