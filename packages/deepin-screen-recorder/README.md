# deepin-screen-recorder

Spec and patches of `deepin-screen-recorder` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `deepin-screen-recorder 6.7.4-4.aurora5`. Screen recording in a Treeland session. `aurora-0001` is a backport of upstream commit 05be16b, which is newer than 6.7.4.

The first four patches are proposed to the Remix as [Fedora-Remix-DDE/Deepin-Desktop-Environment#3](https://github.com/Fedora-Remix-DDE/Deepin-Desktop-Environment/pull/3).

`aurora-0005` is not part of that pull request; it is proposed upstream as [linuxdeepin/deepin-screen-recorder#1130](https://github.com/linuxdeepin/deepin-screen-recorder/pull/1130). Recordings were choppy on Apple GPUs because each frame was read out of GPU memory through a CPU mapping that is not cached: about three new frames per second at 2560x1440. The patch reads the frame back through the GPU and keeps the CPU mapping as the fallback.

`aurora-0006` removes the lines that the magnifier left behind and the partial frames around the tool buttons at fractional scales. The cause is in QtWayland, which commits an incomplete buffer when a widget reads the backing store while it is being painted. Not sent upstream yet.

### Patch100: [`aurora-0001-backport-repair-treeland-recording-session-lifecycle.patch`](aurora-0001-backport-repair-treeland-recording-session-lifecycle.patch)

**fix: repair Treeland recording session lifecycle**

1. Keep the screenshot daemon idle without owning ScreenRecorder.
2. Scope ScreenRecorder ownership to active screenshot or record sessions.
3. Start recording with an X11-compatible adjustable selection flow.
4. Bind tooltips and cursors to the active capture window.

### Patch101: [`aurora-0002-record-fall-back-when-ffmpeg-has-no-libx264.patch`](aurora-0002-record-fall-back-when-ffmpeg-has-no-libx264.patch)

**record: fall back to another encoder when FFmpeg has no libx264**

The Treeland frame pump always passes "-c:v libx264" to FFmpeg. FFmpeg
builds without that encoder, such as Fedora's ffmpeg-free, exit with
"Unknown encoder 'libx264'" as soon as a recording starts, so the
recording fails and no file is written.

### Patch102: [`aurora-0003-recordtime-stop-over-dbus-even-on-wayland.patch`](aurora-0003-recordtime-stop-over-dbus-even-on-wayland.patch)

**recordtime: stop over D-Bus even when the session looks like Wayland**

On mips, sw_64, loongarch and aarch64 the dock time widget stops a
recording in a Wayland session by writing stopRecord.txt, which the
legacy Wayland recorder polls, and skips the D-Bus stopRecord call. A
Treeland session is meant to be excluded through DDE_CURRENT_COMPOSITOR,
but the widget runs inside trayplugin-loader, and
dde-tray-loader@.service starts that with DDE_CURRENT_COMPOSITOR unset.
The session is then taken for plain Wayland, only the file is written,
and the Treeland recorder, which listens on D-Bus alone, keeps
recording: clicking the timer in the dock does nothing.

### Patch103: [`aurora-0004-utils-treat-every-qt6-build-as-v23.patch`](aurora-0004-utils-treat-every-qt6-build-as-v23.patch)

**utils: treat every Qt 6 build as a V23+ system**

isSysGreatEqualV23() answers false unless DSysInfo::isDeepin() is true.
On another distribution that ships DDE 25, AudioUtils therefore never
connects to org.deepin.dde.Audio1, the system audio device is reported
as unavailable and a recording set to "microphone and system audio"
keeps the microphone only. voiceVolumeWatcher falls back to the V20
service name, which does not exist either.

### Patch104: [`aurora-0005-capture-read-linear-dma-buf-frames-back-through-the-gpu.patch`](aurora-0005-capture-read-linear-dma-buf-frames-back-through-the-gpu.patch)

**capture: read LINEAR DMA-BUF frames back through the GPU first**

convertDma() reads a LINEAR DMA-BUF through gbm_bo_map() and swaps red
and blue one pixel at a time, straight out of the mapping. That mapping
is not always cached. On Apple GPUs (Mesa asahi) it reads at about
230 MB/s: one 2560x1440 frame takes 275 ms and one 3456x2234 frame
580 ms, so a 24 fps recording gets about three new frames per second
and repeats the previous frame in all the other slots.

### Patch105: [`aurora-0006-mask-complete-the-back-buffer-before-children-paint.patch`](aurora-0006-mask-complete-the-back-buffer-before-children-paint.patch)

**mask: complete the back buffer before the children paint**

With a fractional scale, moving the pointer during the selection leaves
one pixel wide lines behind the magnifier, and hovering the toolbar
leaves partial frames around the buttons.
