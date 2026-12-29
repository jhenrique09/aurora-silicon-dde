# treeland

Spec and patches of `treeland` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `treeland 0.12.6-4.20261226git.aurora21`. Brightness of a panel that has a backlight and no gamma LUT, with a perceptual curve; corner radius of popups shown again; the Info key; lines around a software cursor; the dock that vanished with a high window opacity; selections lost in Zed while fcitx5 runs; menus that opened on the screen next to a maximized window; a crash when an application updates a cursor that is no longer shown; night light through the color matrix of the CRTC; fingerprint on the lock screen; a mode list that changes in a running session; a transient white point; the version centered next to the logo of the login and lock screens, and the name and logo of a remix of Fedora there; no cursor in screenshots and recordings that did not ask for it; new windows of Firefox, Thunderbird and other GTK 3 applications in the size they ask for.

Build the `ddm` and `dde-wlroots` of this project first: the spec needs `ddm-devel(fingerprint-unlock)` and the `.aurora5` dde-wlroots, which is linked statically.

`aurora-0002` and the rounding part of `aurora-0001` are proposed upstream as [linuxdeepin/treeland#1919](https://github.com/linuxdeepin/treeland/pull/1919), `aurora-0301` as [#1920](https://github.com/linuxdeepin/treeland/pull/1920), `aurora-0008` as [#1928](https://github.com/linuxdeepin/treeland/pull/1928), `aurora-0009` as [#1926](https://github.com/linuxdeepin/treeland/pull/1926), `aurora-0010` as [#1927](https://github.com/linuxdeepin/treeland/pull/1927). `aurora-0011` as [#1930](https://github.com/linuxdeepin/treeland/pull/1930), for the crash reported in [#1929](https://github.com/linuxdeepin/treeland/issues/1929). `aurora-0003` as [#1951](https://github.com/linuxdeepin/treeland/pull/1951), `aurora-0013` as [#1949](https://github.com/linuxdeepin/treeland/pull/1949), `aurora-0014` as [#1950](https://github.com/linuxdeepin/treeland/pull/1950) and `aurora-0016` as [#1952](https://github.com/linuxdeepin/treeland/pull/1952). `aurora-0012` and `aurora-0015` have not been sent upstream yet.

### Patch100: [`aurora-0001-output-apply-backlight-brightness-without-gamma-lut.patch`](aurora-0001-output-apply-backlight-brightness-without-gamma-lut.patch)

**output: accept a backlight write that is within one hardware step**

Output::setOutputColor() compared the brightness read back from the
backlight with the requested one using qFuzzyCompare(). The backlight
rounds to whole hardware steps (75.2 of 500 becomes 76), so the two
values are rarely equal and a successful write was reported as failed.
On an output without a gamma LUT, which cannot make up the difference,
the request then finished as "failed" and the brightness was never
saved. That is the case on Apple Silicon laptops, where the display
coprocessor exposes no gamma LUT.

### Patch101: [`aurora-0002-backlight-fix-single-backlight-heuristic.patch`](aurora-0002-backlight-fix-single-backlight-heuristic.patch)

**backlight: fix the single backlight heuristic for the internal panel**

Backlight::createForOutput() falls back to "the only backlight device
belongs to eDP-1" when no device matches the connector id. The
directory listing used QDir::NoDot, which still returns "..", so a
system with one backlight device was counted as having two and the
fallback never matched.

### Patch102: [`aurora-0003-backlight-perceptual-curve-on-linear-backlights.patch`](aurora-0003-backlight-perceptual-curve-on-linear-backlights.patch)

**backlight: use a perceptual curve on linear backlights**

The brightness of an output was written to the backlight as a plain
fraction of its range. On a backlight whose levels are proportional to
the luminance of the panel, equal steps then look very unequal: on a
500 nit panel the first 10% step covers about a third of the range the
eye perceives, and the last one almost nothing.

### Patch103: [`aurora-0004-surface-keep-decoration-radius-when-mapped-again.patch`](aurora-0004-surface-keep-decoration-radius-when-mapped-again.patch)

**surface: keep the decoration radius when a surface is mapped again**

A treeland-decoration context belongs to the wl_surface, not to its shell
role. Qt keeps the wl_surface when a window is hidden and destroys only
the role, so the context outlives the SurfaceWrapper, and DTK does not
send set_corner_radius again when the window is shown.

### Patch104: [`aurora-0005-seat-map-xf86info-keysym.patch`](aurora-0005-seat-map-xf86info-keysym.patch)

**seat: map the XF86Info keysym to Qt::Key_Info**

WSeat converts keysyms with QXkbCommon::keysymToQtKey(). Qt has
Qt::Key_Info, and QKeySequence names it "Info", but its keysym table has
no entry for XF86Info, the keysym of evdev KEY_INFO. The key reached the
compositor as key 0, so a shortcut bound to "Info" never matched and a
shortcut capture rejected the key.

### Patch105: [`aurora-0006-renderer-clear-whole-target-on-full-render-region.patch`](aurora-0006-renderer-clear-whole-target-on-full-render-region.patch)

**renderer: clear the whole target when the render region is full**

With damage tracking in its default mode a preserved render target is
not cleared by the load operation of the render pass. WSGBatchRenderer
clears the render region with a quad instead, and for a full render
region it limited that clear to the viewport rect.

### Patch106: [`aurora-0007-cursor-load-image-for-the-scale-of-its-output.patch`](aurora-0007-cursor-load-image-for-the-scale-of-its-output.patch)

**cursor: load the cursor image for the scale of its output**

WQuickCursor loaded its xcursor image for the device pixel ratio of the
render window, which is the largest scale of all outputs. Every output
has its own cursor item, rendered into the cursor layer of that output
at the scale of that output, so on an output with a smaller scale the
image was too large and was scaled down: with the internal panel at
175% and an external display at 125%, the 48 pixel image covered 34.29
pixels of the external display.

### Patch107: [`aurora-0008-renderer-do-not-let-a-border-without-fill-occlude.patch`](aurora-0008-renderer-do-not-let-a-border-without-fill-occlude.patch)

**renderer: do not let a border without a fill occlude**

Qt generates no geometry for the fill of a Rectangle whose color is
transparent, and turns blending off for its material when the border is
opaque. The damage tree took such a material for "the whole bounding rect
is opaque" and culled everything below the rectangle, although only the
border itself covers anything.

### Patch108: [`aurora-0009-text-input-v3-only-clear-a-preedit-the-client-shows.patch`](aurora-0009-text-input-v3-only-clear-a-preedit-the-client-shows.patch)

**text-input-v3: only clear a preedit the client shows**

A commit of the input method without set_preedit_string was forwarded as an
empty preedit_string every time. That is right while the client shows
composing text, which has to go away, but the event also replaces the
selected text of the client, and fcitx5 answers every done with an empty
commit. A client that reports its cursor rectangle therefore got an empty
preedit after each cursor movement.

### Patch109: [`aurora-0010-popup-keep-a-popup-anchored-at-the-output-edge-on-its-output.patch`](aurora-0010-popup-keep-a-popup-anchored-at-the-output-edge-on-its-output.patch)

**popup: keep a popup anchored at the output edge on its output**

The output a popup is constrained to is the one that contains its anchor
point. For an anchor on the right or bottom side, that point is the
exclusive edge of the anchor rect. When the rect ends where the output ends,
as the buttons at the end of the toolbar of a maximized window do, the point
is the first pixel of the next output, and the popup was moved there.

### Patch110: [`aurora-0011-cursor-disconnect-a-dropped-surface-item.patch`](aurora-0011-cursor-disconnect-a-dropped-surface-item.patch)

**cursor: disconnect a dropped surface item before deleting it**

When the compositor stops showing the cursor surface of a client, because
the pointer left its window or another window appeared under it,
WQuickCursor resets cursorSurfaceItem and deletes the item later. Until the
event loop does that, the item keeps following its surface, which is still
alive. A commit that changes the buffer offset, handled in the same
iteration of the event loop, then reached the slot that reads the offset
from cursorSurfaceItem. That is null by then, and the compositor crashed.

### Patch111: [`aurora-0012-dock-preview-show-tooltips-above-the-popups-of-the-dock.patch`](aurora-0012-dock-preview-show-tooltips-above-the-popups-of-the-dock.patch)

**dock-preview: show tooltips above the popups of the dock**

The dock hands its tooltips to the compositor, which draws them in the same
item as the window previews. That item was put in the layer of the dock,
below the layer of the popups. The panel with the hidden tray icons is a
popup, so the tooltip of an icon in it that opens over the panel, like the
ones of the second row, was behind the panel and could not be read.

### Patch112: [`aurora-0013-lockscreen-center-the-version-next-to-the-logo.patch`](aurora-0013-lockscreen-center-the-version-next-to-the-logo.patch)

**lockscreen: center the version next to the logo**

The login and lock screens show the logo of the distribution and its version
in a row, in the bottom left corner. A row aligns its items at the top, and
the text is less tall than the logo, so the version was above the middle of
the logo.

### Patch113: [`aurora-0014-lockscreen-show-the-name-and-logo-of-a-fedora-remix.patch`](aurora-0014-lockscreen-show-the-name-and-logo-of-a-fedora-remix.patch)

**lockscreen: show the name and logo of a Fedora remix**

On Fedora the corner of the login and lock screens shows the logo of Deepin
and "45 fedora". A remix that carries this desktop has a name and a logo of
its own in os-release(5), and neither reaches these screens.

### Patch114: [`aurora-0015-output-keep-the-cursor-out-of-captures-that-did-not-ask-for-it.patch`](aurora-0015-output-keep-the-cursor-out-of-captures-that-did-not-ask-for-it.patch)

**output: keep the cursor out of captures that did not ask for it**

An output without a plane for the cursor gets a frame with the cursor painted
into it. Screen captures copy this frame, so every screenshot and recording
contained the cursor. The screenshot tool showed it as a second pointer that
did not move, below the real one.

### Patch115: [`aurora-0016-surface-send-enter-only-after-a-window-is-mapped.patch`](aurora-0016-surface-send-enter-only-after-a-window-is-mapped.patch)

**surface: send wl_surface.enter only after a window is mapped**

A new window was told which output it is on as soon as it was created, before
its first configure. GTK 3 reacts to the event by updating the scale of the
window, and replaces the size the application asked for with the size the
unmapped window has, a 200x200 placeholder. The configure that follows leaves
the size to the client, so the window opened tiny. Firefox and Thunderbird
always did unless they were maximized, and so does any GTK 3 application that
realizes a window before it resizes it.

### Patch201: [`aurora-0201-output-apply-color-temperature-through-color-matrix.patch`](aurora-0201-output-apply-color-temperature-through-color-matrix.patch)

**output: apply the color temperature through the color matrix without a gamma LUT**

Output::setOutputColor() turns the color temperature and the brightness
into one gain per channel and commits them as a linear gamma ramp. An
output without a gamma LUT could not take a color temperature at all, so
the night light did nothing there. That is the case on Apple Silicon
laptops: the display coprocessor exposes a color matrix (the KMS "CTM"
property of the CRTC) and no gamma LUT.

### Patch202: [`aurora-0101-lockscreen-ask-ddm-for-a-fingerprint-conversation.patch`](aurora-0101-lockscreen-ask-ddm-for-a-fingerprint-conversation.patch)

**lockscreen: ask ddm for a fingerprint conversation**

The lock screen sends the user and the password to ddm and waits for the
answer. With a ddm that advertises Capability::FingerprintUnlock it can
also ask for a fingerprint conversation that runs next to the password
prompt; ddm unlocks the session on a PAM success of either, and tells
the greeter with the UserActivateMessage it already handles. Treeland
runs as the "dde" user and never talks to PAM or to fprintd for this.

### Patch203: [`aurora-0102-lockscreen-show-own-texts-for-the-fingerprint-reader.patch`](aurora-0102-lockscreen-show-own-texts-for-the-fingerprint-reader.patch)

**lockscreen: show own texts for the fingerprint reader**

The lock screen showed the messages of the PAM conversation that DDM runs
for the fingerprint reader. They change with every touch ("Place your
finger on the reader", "Failed to match fingerprint", "Verification timed
out"), so the hint under the password field kept flipping, they come in the
locale of the daemon, and the prompt stayed on the screen in cases where
the reader no longer answered.

### Patch301: [`aurora-0301-output-choose-the-mode-again-when-the-mode-list-changes.patch`](aurora-0301-output-choose-the-mode-again-when-the-mode-list-changes.patch)

**output: choose the mode again when the mode list of an output changes**

An output of the DRM backend can get another mode list while it stays
connected. dde-wlroots then sends request_state, with the new preferred
mode if the default changed, and OutputManager committed that request as it
was: right for a nested output, which only ever asks for the size of its
window, but not for a screen. It would drop a resolution chosen by the user,
skip the windows, the other outputs and the saved settings, and fail on a
screen that is powered off.

### Patch401: [`aurora-0401-output-transient-white-point.patch`](aurora-0401-output-transient-white-point.patch)

**output: add a transient white point next to the color temperature**

The color temperature of an output is the night light setting: one value
that treeland_output_picture_control_v2 sets, that is saved in the output
configuration and reported back to every client. A second source of color
adjustment, such as a service that follows an ambient light sensor which
reports the color of the light, has nowhere to go. Writing through the
picture control would overwrite the value the user chose, save its own
value on every step of a fade and move the slider in the Control Center.

### Patch402: [`aurora-0103-lockscreen-keep-the-fingerprint-reader-listening.patch`](aurora-0103-lockscreen-keep-the-fingerprint-reader-listening.patch)

**lockscreen: keep the fingerprint reader listening while the screen is lit**

A lock that lasted a few minutes took the password only. The reader waits
for 30 seconds, and the greeter started it again at most ten times per lock,
on activity. The HoverHandler of the lock screen counted as activity, and it
reported a point whenever a conversation ended: in the log the next one
starts within the same second every time, also on a screen that was off with
nobody there. All ten were used up within five and a half minutes.
