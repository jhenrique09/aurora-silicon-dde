# Building

Nobody needs to build anything to install: the
[Copr of this project](https://copr.fedorainfracloud.org/coprs/jhenrique09/aurora-silicon-dde/)
has every package, built for `fedora-45-aarch64`. This is for those who want
their own builds, to change a patch or to try a fix.

## Status

Current as of 26 December 2026.

- `scripts/copr-build-all.sh` created the Copr of this project and submitted
  the 16 packages; all of them built.
- Every package was also built from the same files with `rpmbuild` in a
  Fedora 45 container, on the test machine. Those local builds are the ones
  in use there.
- Nothing was built for x86_64.

## How a package is put together

Every package is a directory, `packages/<name>/`, with its spec, the files
the spec names, and a README.

**A changed DDE package** keeps the spec of the Remix
([Fedora-Remix-DDE/Deepin-Desktop-Environment](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment)),
with these changes only:

- `Patch` and `Source` lines for the files next to the spec. They are URLs of
  the `main` branch of this repository, because the Copr downloads every
  source from the URL in the spec. The patches and sources of the Remix are
  still downloaded from the Remix.
- A `.auroraN` suffix on `Release`. With the priority of the Copr, it makes
  dnf prefer the package to the one of the Remix with the same version.
- What a patch needs to build: a `BuildRequires`, a `%check`.

The patches are named `aurora-NNNN-<subject>.patch`, are in `git format-patch`
form, and are applied in the order the spec lists them. The README of the
package explains each one.

**A new package** holds its whole source next to the spec. The three that are
built from a tarball also carry it, written with fixed timestamps from the
same files, because the Copr needs a URL to download.

## The build order

Two packages need another package of this project in the buildroot:

- `treeland` links `dde-wlroots` statically and builds against `ddm`, so
  those two are built first. `dde-wlroots` is only needed at build time: no
  installed system has it.
- `aurora-dde-trackpad-dcc` builds against `dde-control-center`.

Everything else builds with Fedora 45 and the Copr of the Remix. The Aurora
repository is not needed to build, and the Copr does not have it.

## In a Copr project of your own

You need `podman`, and the API token of a Fedora account in
`~/.config/copr`: log in at <https://copr.fedorainfracloud.org/api/> and save
what the page shows. The token expires; the page shows the date.

```bash
scripts/copr-build-all.sh                    # every package, in dependency order
scripts/copr-build-all.sh my-project         # into <you>/my-project
scripts/copr-build-all.sh my-project treeland ddm   # only these, together
```

The script runs `copr-cli` in a container, so nothing is installed on the
host. It:

1. Creates the project `<you>/aurora-silicon-dde`, if it does not exist, for
   `fedora-45-aarch64` only, with the Copr of the Remix as a build repository
   and with repository priority 50.
2. Submits each spec by its URL on the `main` branch of this repository. To
   build from a fork, change the `raw=` line of the script and the URLs in
   the specs to your fork.
3. Prints the page of the builds. The first batch took 19 minutes;
   `treeland`, which waits for it, 36.

Then install from it as the guides describe, with your project in place of
`jhenrique09/aurora-silicon-dde`.

## Locally, with rpmbuild

In a Fedora 45 container on an aarch64 machine, with the Copr of the Remix
enabled for the build dependencies:

```bash
dnf -y install rpm-build rpmdevtools dnf5-plugins
dnf -y copr enable mozixun/Fedora-DDE-Remix
cp packages/<name>/* ~/rpmbuild/SOURCES/
spectool -g -C ~/rpmbuild/SOURCES packages/<name>/<name>.spec
dnf -y builddep packages/<name>/<name>.spec
rpmbuild -bb packages/<name>/<name>.spec
```

`spectool` downloads the sources the spec names by URL, the files of this
repository among them; copy the directory over afterwards if you are testing
a local change, so that your files are the ones the build uses. For
`treeland`, build and install `ddm` and `dde-wlroots-devel` first.

## Checks

```bash
tools/check.py
```

It needs Python 3 and nothing else. It verifies, for each package, that:

- the spec is named after its directory;
- every patch in the directory is listed in the spec, and every `aurora-`
  patch the spec lists is in the directory;
- every URL of this repository in the spec points at a file that exists in
  the same directory, so the Copr can download it;
- every patch has a `From:` and a `Subject:` header;
- the package has a README.

It does not build anything.
