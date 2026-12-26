# Getting help

## Start here

- [Getting started](docs/GETTING_STARTED.md) covers the repositories, the
  first login, Touch ID, updates and removal, and has "If the desktop does
  not come up".
- The two install guides, [over the KDE image](docs/INSTALL_OVER_KDE.md) and
  [clean on Fedora minimal](docs/INSTALL_MINIMAL.md), say at the top which of
  their steps were run on a Mac and which were not.
- [The README](README.md) lists what works and what does not, yet.

## Where to ask

Three projects meet on your Mac, and a problem is fixed fastest where it
lives.

| You have | Go to |
| --- | --- |
| A question about installing or using DDE on an Aurora system | [An issue here](https://github.com/jhenrique09/aurora-silicon-dde/issues/new/choose), with the question form |
| Something on this hardware that does not work under DDE: brightness, sound, the notch, Touch ID, displays, the lock screen | [A bug report here](https://github.com/jhenrique09/aurora-silicon-dde/issues/new/choose) |
| A dnf conflict that involves a package with `.aurora` in its release | [A bug report here](https://github.com/jhenrique09/aurora-silicon-dde/issues/new/choose) |
| A problem that also happens under Aurora's KDE or GNOME: the kernel, the GPU driver, Wi-Fi, suspend, the installer | [Aurora](https://github.com/aurora-silicon) |
| A DDE problem that has nothing to do with the hardware, or a DDE package this project does not change | The [issue center of the Fedora Remix DDE](https://github.com/Fedora-Remix-DDE/issue-center) |
| A bug in a DDE application on every distribution | [Deepin](https://github.com/linuxdeepin), in the repository of the application |
| A security problem in what this project ships | [A private advisory](https://github.com/jhenrique09/aurora-silicon-dde/security/advisories/new), never an issue |

Not sure which it is? Ask here; a wrong guess costs nothing. To tell a DDE
problem from a hardware one, check whether it also happens in a Plasma
session, if you still have one.

Search first: the answer may already be there.

## What a report needs

- The Mac: model and chip.
- `rpm -q treeland ddm dde-control-center dde-daemon dde-services kernel-aurora`.
- Which guide you followed, and the step where it went wrong.
- For a desktop that does not start:
  `journalctl -b -u ddm -u treeland -u dde-seatd --no-pager | tail -100`.

Logs carry your user name and host name; replace them if you mind.

## What the project cannot help with

- **Macs with Intel processors, and other distributions.** The packages are
  built for Fedora 45 on aarch64, for an Aurora system.
- **DDE on other hardware.** Most fixes here are not specific to Apple
  hardware, but they reach other machines through the Remix and Deepin, where
  each one is sent.
- **Aurora itself.** The kernel, the drivers and the installer are Aurora's.

This is a personal, volunteer project, not part of, nor endorsed by, Aurora,
Fedora Remix DDE, Deepin or Apple. Answers come when someone has the time.
