# dde-tray-loader

Spec and patches of `dde-tray-loader` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `dde-tray-loader 6.3.2-2.aurora1`. Tray items are told where they were clicked, so X11 applications that open a menu of their own open it next to the icon. Needs the `dde-shell` of this project; with another one nothing changes.

### Patch100: [`aurora-0001-application-tray-tell-items-where-they-were-clicked.patch`](aurora-0001-application-tray-tell-items-where-they-were-clicked.patch)

**fix(application-tray): tell items where they were clicked**

Activate and ContextMenu of StatusNotifierItem take the position of the
click, and we always sent (0, 0). Applications that open a window of their
own next to the icon had to guess. Under XWayland the pointer position they
fall back to is the last one seen over an X11 window, so the window opened
in an unrelated place.
