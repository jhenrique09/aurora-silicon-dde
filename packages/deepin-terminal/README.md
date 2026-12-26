# deepin-terminal

Spec and patches of `deepin-terminal` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

The spec of the Remix with one change: the package keeps `/usr/share/terminalwidget6/`, where the color schemes and keyboard layouts are loaded from at run time. Without it the selected theme is not applied. Proposed to the Remix as [Fedora-Remix-DDE/Deepin-Desktop-Environment#2](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment/pull/2).
