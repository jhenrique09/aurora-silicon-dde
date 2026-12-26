# Installing

There is no installer image and no package repository for this project yet.
What exists is the specs in [`packages/`](../packages), which build in a
Copr project of your own.

This was done once, on a MacBook Pro (M1 Max) with the KDE image of Aurora
Fedora Remix 45, by installing DDE next to Plasma. A clean install on top of
the Fedora minimal profile of Aurora is the plan and has not been done.

## 1. DDE from the Remix

On an Aurora system that is up to date:

```
sudo dnf copr enable mozixun/Fedora-DDE-Remix
sudo dnf install dde-desktop-comps
sudo dnf group install dde-desktop
```

With dnf5 the command is `group install`. If dnf lists removals or
replacements, stop and look at them first.

## 2. The packages of this repository

Build them in your Copr account. You need the API token of a Fedora account
in `~/.config/copr` (log in at <https://copr.fedorainfracloud.org/api/> and
save what the page shows) and `podman`:

```
scripts/copr-build-all.sh
```

It creates the project `<you>/aurora-silicon-dde` for `fedora-45-aarch64`,
with the Remix Copr as a build repository, and submits every package. The
script has not been run against the Copr yet; it only uses `copr-cli create`
and `copr-cli build`.

Then enable the project and upgrade:

```
sudo dnf copr enable <you>/aurora-silicon-dde
sudo dnf upgrade --refresh
sudo dnf install aurora-dde-platform dde-fprintd-bridge aurora-dde-whitepoint
```

- The changed DDE packages have the same names as the ones of the Remix and
  a `.auroraN` release, so the upgrade replaces them.
- The project is created with repository priority 50. Without it, a newer
  package from the Remix that does not have the patches yet would replace
  the patched one.
- `aurora-camera-denoise` is the exception. The Aurora repository is
  configured with `priority=1`, and dnf takes a package from the repository
  with the lowest priority value even when another one has a newer build.
  So the upgrade is not expected to pick this build; name the repository to
  install it: `sudo dnf install --repo <id of the Copr repository>
  aurora-camera-denoise`. This was not tried. The next release of the
  package in the Aurora repository replaces it.
- Optional: `aurora-dde-platform-vulkan` (Vulkan renderer for Treeland),
  `aurora-dde-trackpad` and `aurora-dde-trackpad-dcc` (Force Touch trackpad
  settings). Their READMEs say when they apply.

## 3. Log in with ddm

On the KDE image, where the display manager is Plasma Login:

```
sudo systemctl disable plasmalogin && sudo systemctl enable ddm
sudo reboot
```

After the reboot, `readlink /etc/systemd/system/display-manager.service`
should name `ddm.service`.

## If the desktop does not come up

1. Switch to a text console: Ctrl+Alt+F3.
2. See what failed: `journalctl -b -u ddm -u treeland -u dde-seatd --no-pager | tail -50`.
3. Look for SELinux denials: `sudo ausearch -m avc -ts boot`.
4. Go back to Plasma Login: `sudo systemctl disable ddm && sudo systemctl enable plasmalogin`.
