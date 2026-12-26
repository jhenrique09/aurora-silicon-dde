## What and why

<!-- What this pull request changes, and the problem it solves on the hardware. Link the issue: "Fixes #123". -->

## How it was tested

<!-- The Mac (model and chip), how the package was built (Copr project or rpmbuild), and what you checked with it installed. Say what you could not test. -->

## Where the fix belongs

<!-- A patch to a DDE package should also go to its project of origin. Link the pull request there, or say why it stays here (specific to Aurora, not accepted, not sent yet). -->

## Checklist

- [ ] `tools/check.py` passes.
- [ ] Each commit is one change, with an imperative subject under 72 characters, prefixed with the package (`treeland: ...`), and a body that says why.
- [ ] A changed package has a new `Release` (`.auroraN`) and a `%changelog` entry.
- [ ] A new or changed patch is in `git format-patch` form, with a message that explains it, and is listed in the spec and in the README of the package.
- [ ] The tables in `README.md` match the new release and state.
- [ ] Code, comments, patches, documentation, and commit messages are in English.
- [ ] No credentials, tokens, or real home paths.
