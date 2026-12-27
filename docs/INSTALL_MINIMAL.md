# Clean install on the Fedora minimal profile

This starts from the **Fedora minimal** profile of the Aurora installer, a
system with no desktop at all, and puts DDE on it. KDE Plasma is never
installed.

To keep an existing KDE install instead, see
[Install over the KDE image](INSTALL_OVER_KDE.md). What both paths share (the
repositories, the first login, Touch ID, updates, problems) is in
[Getting started](GETTING_STARTED.md).

## Status

Current as of 26 December 2026.

**This path has not been run on a Mac.** The test machine, a MacBook Pro
16-inch with an M1 Max, got DDE on top of the KDE image. What stands behind
the steps below:

| Step | State |
| --- | --- |
| What the minimal profile contains | Read from the image description of Aurora (`images/configure.py` of [fedora-aurora](https://github.com/aurora-silicon/fedora-aurora)), not from an installed system |
| Steps 2 and 3, the network and the repositories | The same commands as on the KDE image, where they were run |
| Step 4, the packages | Installed for real in a Fedora 45 container with the Aurora repository and both Coprs enabled: dnf resolved the DDE group without a conflict and took every changed package from this project. A container has no kernel of its own, no display and no systemd running, so nothing was started |
| Steps 5 and 6, the login screen and the first boot into DDE | Not run on this profile. The packages and the display manager are the ones in daily use on the test machine |

Expect to be the first, keep the second way in of step 2 open until the
desktop is up, and report what happens.

## What the minimal profile gives you

| Area | In the minimal profile |
| --- | --- |
| Kernel, boot chain, firmware | Yes: `kernel-aurora`, `aura`, `uboot-aurora`, `aurora-firmware` |
| GPU | Yes: `mesa-aurora-dri-drivers`, `mesa-aurora-vulkan-drivers` |
| Network | Yes: NetworkManager with Wi-Fi, and `aurora-wifisync`, which brings the networks macOS knows |
| Sound | Yes: `aurora-audio`, `speakerguardd-v2`, PipeWire and WirePlumber |
| Apple platform | Yes: `aurora-platform`, `aurora-sep`, `libfprint`, Aurora's `upower`, `bolt` |
| Aurora repository | Yes, signed, with `priority=1` |
| First boot | Yes: a text assistant that creates your account |
| SSH server | Installed, switched off |
| A desktop, a login screen | **No.** The system boots to a text console (`multi-user.target`) |
| Aurora boot splash, GameMode | **No.** They come with the desktop profiles only; step 4 adds them |

## What you need

- An Apple Silicon Mac, and the Aurora installer on macOS.
- This guide open on another device: until step 6 there is no browser on the
  Mac.
- The Wi-Fi password, in case the networks of macOS do not come over.
- About 2 GB to download.

## 1. Install the minimal profile

On macOS, run the Aurora installer and choose **Fedora minimal**. Reboot into
it and finish the first-boot assistant, which creates your account and
password. You end up at a text login; log in.

## 2. Network, updates, and a second way in

```bash
nmcli device status
nmcli device wifi list
nmcli device wifi connect "NETWORK NAME" --ask
ping -c 3 fedoraproject.org
sudo dnf upgrade --refresh
```

Reboot if the kernel was updated.

Switch SSH on until the desktop works. If the screen stays black after step
5, this is how you get back in without it:

```bash
sudo systemctl enable --now sshd
ip -4 addr show | grep inet
```

## 3. Enable the repositories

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

## 4. Install DDE

```bash
sudo dnf install dde-desktop-comps
sudo dnf group install dde-desktop
sudo dnf install aurora-dde-platform aurora-dde-whitepoint
```

- With dnf5 the command is `group install`; the `groupinstall` on the page of
  the Remix Copr does not exist.
- This is a large transaction: the group brings Qt, the multimedia libraries
  and everything else a desktop needs, which the minimal profile does not
  have. In the container it was about 900 packages and 2 GB.
- **If dnf lists removals, replacements or downgrades, answer no** and look at
  them first.
- `aurora-dde-platform` hides the notch for ddm and sets the keyboard
  shortcuts and the power button for this hardware. It also brings
  [more themes](GETTING_STARTED.md#themes). `aurora-dde-whitepoint`
  makes the white point follow the ambient light once it is turned on
  (`aurora-dde-whitepoint enable`; it is off by default). `dde-fprintd-bridge`,
  which the fingerprint page of the Control Center needs, comes with the
  Control Center of this project.

Then what the desktop profiles of Aurora carry and the minimal one does not:

```bash
sudo dnf install plymouth-theme-aurora gamemode aurora-gamemode
sudo dnf install fprintd-pam
sudo authselect enable-feature with-fingerprint
```

The first line is Aurora's boot splash and GameMode. The other two let `sudo`
and the authentication dialogs take a fingerprint; enrolling a finger comes
later, in the Control Center. In the container the DDE group had already
brought `fprintd-pam` and the splash, and the fingerprint feature of
authselect was off.

The DDE group has a file manager, a terminal, an editor, a media player and
a software centre, and no web browser. Package groups of Fedora fill the
gaps; these are the ones the KDE image has:

```bash
sudo dnf install firefox
sudo dnf group install fonts multimedia printing
```

Optional packages of this project are listed in
[Getting started](GETTING_STARTED.md#optional-packages), which also says how
to [remove Discover](GETTING_STARTED.md#removing-discover), the software
centre, if you do not want one.

Check that the changed packages came from this project. Each has `.aurora` in
its release:

```bash
rpm -q treeland ddm dde-control-center dde-daemon dde-services dde-polkit-agent
```

## 5. Boot to the login screen

The minimal profile boots to a text console. Make the graphical target the
default and ddm the display manager:

```bash
sudo systemctl enable ddm
sudo systemctl set-default graphical.target
sudo reboot
```

After the reboot the ddm login screen should come up. Log in with your
password; the session is DDE on the Treeland compositor.

## 6. Check

From a terminal in the session, or over SSH:

```bash
systemctl get-default                                  # graphical.target
readlink /etc/systemd/system/display-manager.service   # ends in ddm.service
cat /sys/class/drm/card*-eDP-*/notch                   # hidden, on a Mac with a notch
```

[The first login](GETTING_STARTED.md#the-first-login) goes through the rest:
brightness, sound, Touch ID, an external display, sleep. Once the desktop has
survived a few reboots, switch SSH off again if you do not use it:
`sudo systemctl disable --now sshd`.

## If the login screen does not come up

There is no other desktop to fall back to, only the text console
(Ctrl+Alt+F3; on the Mac's keyboard, Ctrl+Option+fn+F3) and SSH.

1. See what failed:
   `journalctl -b -u ddm -u treeland -u dde-seatd --no-pager | tail -50`.
2. Look for SELinux denials: `sudo ausearch -m avc -ts boot`.
3. Boot to the text console again while you look into it:
   `sudo systemctl set-default multi-user.target`, then reboot.
4. If you need a desktop now, Plasma installs on top:
   `sudo dnf group install kde-desktop`, then
   `sudo systemctl disable ddm && sudo systemctl enable plasmalogin` and
   `sudo systemctl set-default graphical.target`. That is the KDE image's
   desktop, with Aurora's own integration.

[Getting started](GETTING_STARTED.md#if-the-desktop-does-not-come-up) has
more, and [SUPPORT.md](../SUPPORT.md) says where to report it.
