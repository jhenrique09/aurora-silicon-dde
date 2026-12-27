# Security

## Scope

This project ships patches to the packages of a desktop and a few packages
of its own. Installing them changes who can do what on a system, in these
places:

| Piece | Package | What it does with privilege |
| --- | --- | --- |
| Fingerprint unlock of the lock screen | `ddm`, `treeland` | ddm runs a second PAM conversation, `/etc/pam.d/ddm-fingerprint`, for the owner of a session that is already open, and unlocks the session when it or the password conversation succeeds. The login screen never uses it |
| Fingerprint enrolment | `dde-fprintd-bridge` | A D-Bus system service that runs as root, because fprintd only lets root act for another user. It checks the caller through polkit, talks to the system bus only, and is sandboxed by its systemd unit |
| Authentication dialogs | `dde-polkit-agent` | Shows the messages of the fingerprint reader. It does not change who is authorized |
| Trackpad click settings | `aurora-dde-trackpad` | A polkit action that lets the active local user run one helper as root, and a udev rule that runs the same helper to restore the saved level |
| Installing RPM files | `dde-rpm-installer` | Runs without privileges and reads the files with librpm. It requires `dnf5daemon-server`, the D-Bus service of Fedora that installs packages as root after polkit authorized the caller |
| Login drop-ins | `aurora-dde-platform` | Commands that systemd runs as root before ddm and Treeland start: hiding the notch, and, in the `vulkan` subpackage, finding the render node of the GPU |
| The compositor | `treeland`, `dde-wlroots` | Display, colour and input handling of a process every application of the session talks to |

The rest is configuration and unprivileged programs of the user's session.

The DDE packages that this project does not change come from the
[Fedora Remix DDE](https://github.com/Fedora-Remix-DDE), and the kernel,
drivers and base system from [Aurora](https://github.com/aurora-silicon) and
Fedora. Their problems are theirs to fix; see [Out of scope](#out-of-scope).

## What you install

- The packages are built by [Copr](https://copr.fedorainfracloud.org/coprs/jhenrique09/aurora-silicon-dde/)
  from the specs in this repository, and signed with the key of that Copr
  project, which dnf imports on the first install. Copr downloads each
  `Source` and `Patch` from the URL in the spec: the files of this project
  from the `main` branch of this repository, the rest from the Remix and from
  the projects of origin.
- The builds are not reproducible, and nobody else reviews them. The specs
  and every patch are here to be read, and [Building](docs/BUILDING.md) says
  how to build them yourself.
- `scripts/copr-build-all.sh` reads the Copr API token from `~/.config/copr`
  and mounts it read-only into a container. It is never written anywhere
  else. If a token is committed by mistake, revoke it first, then remove it
  from history.

## Supported versions

There are no releases. Only the latest commit on `main`, and the builds of
the Copr made from it, are supported: fixes land there, and a report against
an older build is checked against `main` first.

## Reporting a vulnerability

**Do not open a public issue.** Report it privately, through GitHub:
[open a private security advisory](https://github.com/jhenrique09/aurora-silicon-dde/security/advisories/new).
Only the maintainer sees it.

Please include:

- the package and its version (`rpm -q <package>`), or the commit;
- what an attacker needs: a local account, the unlocked or the locked
  session, physical access, another program of the session;
- the steps that trigger it, and what you observed;
- the impact as you understand it.

Leave out passwords and anything biometric. Logs carry your user name and
host name; replace them if you mind.

## What to expect

- An acknowledgement within seven days.
- An assessment, and a plan or a fix, within thirty days for a confirmed
  problem.
- Credit in the advisory and the fixing commit, unless you would rather stay
  anonymous.
- Disclosure once a fix is on `main` and built in the Copr, coordinated with
  you. If a fix takes longer, we agree on a date together.
- When the problem is in the code of origin and not in a patch of this
  project, help with taking it to Deepin, the Remix or Aurora.

## In scope

- Anything that unlocks a session, or authenticates a user, without a valid
  password or an enrolled fingerprint.
- The fingerprint service: acting for another user without authorization,
  or escaping its sandbox.
- The trackpad helper and the login drop-ins: anything that makes them run
  something else as root.
- A patch of this project that makes the patched program less safe than the
  original.
- The scripts: anything that could expose the Copr token, or make the Copr
  build something other than what this repository holds.

## Out of scope

- DDE packages this project does not change, and problems that are in the
  original code of the ones it does: report those to
  [Deepin](https://github.com/linuxdeepin/developer-center/security) or to
  the [Fedora Remix DDE](https://github.com/Fedora-Remix-DDE/issue-center).
  A report that reaches this project first is passed on.
- The kernel, the GPU driver, fprintd, the Secure Enclave driver and the rest
  of Aurora: report those to [Aurora](https://github.com/aurora-silicon).
- That the fingerprint is weaker than a password. It is offered where the
  desktops of Aurora offer it, and can be turned off in
  `/etc/pam.d/ddm-fingerprint` and with `authselect disable-feature
  with-fingerprint`.

## Safe harbor

Research done in good faith, on your own machine, within this policy, is
welcome: the project will not pursue it. That promise covers this project
only. It cannot speak for Deepin, the Fedora Remix DDE, Aurora or Apple.
