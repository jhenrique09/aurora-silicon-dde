# Contributing

This project has been tested on one Mac. The most useful contribution today
is to run it on another one and say what happened, with the
[install report](https://github.com/jhenrique09/aurora-silicon-dde/issues/new/choose)
form. Code comes second.

## Setup

```bash
git clone https://github.com/jhenrique09/aurora-silicon-dde.git
cd aurora-silicon-dde
tools/check.py     # before every commit
```

The checks need Python 3 and nothing else. To build a package, see
[docs/BUILDING.md](docs/BUILDING.md): in a Copr project of your own with
`scripts/copr-build-all.sh`, or with `rpmbuild` in a Fedora 45 container on
an aarch64 machine.

## Where things are

| Path | Contents |
| --- | --- |
| `packages/<name>/` | The spec, the patches and other files it names, and a README that explains each patch |
| `scripts/copr-build-all.sh` | Creates a Copr project and submits every package in dependency order |
| `tools/check.py` | The checks: each spec and its files agree, and the patches are well formed |
| `docs/` | The install guides, getting started, and how to build; `docs/README.md` is the index |

[docs/BUILDING.md](docs/BUILDING.md) explains how a package is put together.

## Where a fix belongs

This project is the difference between two others, and it should stay small.
Before you write a patch here, find where the problem lives:

| The problem | Where the fix goes |
| --- | --- |
| The kernel, the GPU driver, sound, firmware, the installer | [Aurora](https://github.com/aurora-silicon) |
| A DDE program misbehaves on every distribution | Its repository at [Deepin](https://github.com/linuxdeepin), and here as a patch until a release has it |
| The packaging of DDE for Fedora | [Fedora-Remix-DDE/Deepin-Desktop-Environment](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment), and here until the Remix has it |
| Something only the combination of Aurora and DDE needs | Here: a patch, or one of the `aurora-dde-*` packages |

A patch to a DDE package is expected to go to its project of origin as well.
The README lists, for every package, what was sent and where; a package
leaves this repository when the Remix or Deepin ships its changes.

## What a change needs

- **A test on the hardware.** Say which Mac, how the package was built, and
  what you checked with it installed. Say what you could not test: a fix that
  compiles and was never run is welcome as a draft, labelled as one.
- **A new release.** A changed package gets the next `.auroraN` on `Release`
  and a `%changelog` entry that says what changed.
- **Patches in `git format-patch` form**, named
  `aurora-NNNN-<subject>.patch`, one change each, with a message that
  explains the problem and the fix. List the patch in the spec, by its URL on
  the `main` branch of this repository, and in the README of the package.
- **The spec of the Remix, changed as little as possible.** `Patch` and
  `Source` lines, the release suffix, and what a patch needs to build.
- **The tables in `README.md`**, when a release, a state or the list of
  packages changes.
- **English everywhere**: code, comments, patches, documentation, commit
  messages.

## What never goes in

- Copr API tokens, or any other credential.
- Machine-specific paths such as a real home directory.
- Binary packages. The RPMs are built by Copr from what is here.
- A copy of a whole upstream source tree. A package of DDE is its spec and
  patches; the source is downloaded from the URL in the spec.

## Pull requests

1. For anything larger than a small fix, open an issue first, so that the
   approach is agreed on before the work.
2. Fork the repository and work on a branch named for the change.
3. Run `tools/check.py` before each commit. The maintainer runs it on every
   pull request, and it must pass.
4. Open the pull request and fill in its template. Every pull request is
   reviewed by the maintainer; `main` takes no direct pushes from
   contributors and no force pushes.
5. Answer the review with new commits; resolve every conversation.

The maintainer keeps each package in a working tree with its tests, and
`packages/` is written from there. A pull request that changes `packages/`
is therefore applied to that tree and lands on `main` as a commit with you as
its author, which GitHub may show as closed instead of merged. Pull requests
to everything else are merged by rebase.

Taking part means following the [code of conduct](CODE_OF_CONDUCT.md). Report
a security problem privately, as [SECURITY.md](SECURITY.md) says, never in an
issue.

## Commits

Every change gets its own commit. A change to a package is one commit with
everything it needs: the patch, the spec, the README of the package, and the
tables in `README.md`. Unrelated changes never share a commit.

## Commit messages

```
treeland: clear the whole cursor buffer when outputs differ in scale

The cursor layer kept stale pixels along its edges on a second
output with another scale, which showed as a magenta frame.
```

A subject line under 72 characters that starts with the package, or an
imperative sentence for a change outside `packages/`, and a body that says
why.
