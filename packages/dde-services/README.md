# dde-services

Spec and patches of `dde-services` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `dde-services 6.3.2-0.1.20261225git.aurora1`. Brightness keys and the brightness drop of the power saving mode in a Treeland session.

Both patches are proposed upstream as [linuxdeepin/dde-services#260](https://github.com/linuxdeepin/dde-services/pull/260), and to the Remix as [Fedora-Remix-DDE/Deepin-Desktop-Environment#3](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment/pull/3).

### Patch100: [`aurora-0001-shortcut-port-brightness-keys-to-output-manager-v2.patch`](aurora-0001-shortcut-port-brightness-keys-to-output-manager-v2.patch)

**fix(shortcut): port brightness keys to output manager v2**

The brightness keys talk to the compositor through version 2 of
treeland_output_manager_v1. Treeland no longer advertises that
interface: it was replaced by treeland_output_manager_v2, a separate
interface that starts again at version 1. Every key press then ended
with "output manager v2 is unavailable" and the brightness never
changed.

### Patch101: [`aurora-0002-power-port-brightness-control-to-output-manager-v2.patch`](aurora-0002-power-port-brightness-control-to-output-manager-v2.patch)

**fix(power): port brightness control to output manager v2**

The session power plugin changes the output brightness for the power
saving mode through treeland_output_manager_v1, which Treeland no
longer advertises. It logged "treeland brightness NOT available" at
startup, and turning the power saving mode on or off left the
brightness alone.
