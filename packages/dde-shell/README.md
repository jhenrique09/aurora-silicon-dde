# dde-shell

Spec and patches of `dde-shell` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `dde-shell 6.3.2-3.aurora3`. The dock tells tray plugins where their icons are in a Treeland session. `dde-tray-loader` of this project uses it. Window titles are drawn on whole pixels, so they are no longer blurred with a fractional scale.

### Patch100: [`aurora-0001-dock-report-where-tray-icons-are-on-wayland.patch`](aurora-0001-dock-report-where-tray-icons-are-on-wayland.patch)

**fix(dock): report where tray icons are on Wayland**

The dock tells each tray plugin where its item is on the desktop
(raw_global_pos), from the position Qt has for the dock window. A Wayland
client is not told where its windows are, so that position is (0, 0) and
the items of a dock at the bottom were reported at the top of the desktop.

### Patch101: [`aurora-0002-dock-keep-window-titles-on-whole-pixels.patch`](aurora-0002-dock-keep-window-titles-on-whole-pixels.patch)

**fix(dock): keep window titles on whole pixels**

A title that is cut fades out at the end, which draws it into a layer
first. With a fractional scale neither the size nor the position of that
layer is a whole number of pixels, so it is resampled on the way to the
screen: the letters are blurred, or lose a column of pixels. At 125 % the
second "i" of a title was almost gone.
