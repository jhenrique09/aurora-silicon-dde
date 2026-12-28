# dde-shell

Spec and patches of `dde-shell` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `dde-shell 6.3.2-3.aurora1`. The dock tells tray plugins where their icons are in a Treeland session. `dde-tray-loader` of this project uses it.

### Patch100: [`aurora-0001-dock-report-where-tray-icons-are-on-wayland.patch`](aurora-0001-dock-report-where-tray-icons-are-on-wayland.patch)

**fix(dock): report where tray icons are on Wayland**

The dock tells each tray plugin where its item is on the desktop
(raw_global_pos), from the position Qt has for the dock window. A Wayland
client is not told where its windows are, so that position is (0, 0) and
the items of a dock at the bottom were reported at the top of the desktop.
