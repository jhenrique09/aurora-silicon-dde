# dde-wlroots

Spec and patches of `dde-wlroots` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `dde-wlroots 0.20.2-16.20261225git.aurora5`. Color matrix (CTM) of the CRTC for matrix color transforms, the Vulkan renderer on hardware where the display device has no render node, mode lists that change while an output stays connected, and captures that read the frame without the cursor when they did not ask for it. `aurora-0001`, `aurora-0003` and `aurora-0004` are backports of wlroots commits that are not in a release yet. `aurora-0005` and `aurora-0006` are proposed as [Fedora-Remix-DDE/dde-wlroots-enhanced#1](https://github.com/Fedora-Remix-DDE/dde-wlroots-enhanced/pull/1) and [linuxdeepin/dde-wlroots#14](https://github.com/linuxdeepin/dde-wlroots/pull/14). `aurora-0007` has not been sent upstream yet; the `treeland` of this project needs it.

### Patch100: [`aurora-0001-backend-drm-skip-legacy-gamma-on-crtcs-without-it.patch`](aurora-0001-backend-drm-skip-legacy-gamma-on-crtcs-without-it.patch)

**backend/drm: skip legacy gamma on CRTCs without it**

drm_atomic_connector_prepare() picked the legacy gamma ioctl whenever the
CRTC has no GAMMA_LUT property. Atomic-only drivers without any gamma
support (e.g. apple-dcp on Apple Silicon: no GAMMA_LUT, no
GAMMA_LUT_SIZE, legacy gamma_size 0) were thus routed into
drm_legacy_crtc_set_gamma(), which fails, and that cancels the whole
atomic commit.

### Patch101: [`aurora-0002-backend-drm-program-crtc-ctm-for-matrix-color-transforms.patch`](aurora-0002-backend-drm-program-crtc-ctm-for-matrix-color-transforms.patch)

**backend/drm: program the CRTC CTM for matrix color transforms**

The DRM backend only took 3x1D LUT color transforms, programmed as the
GAMMA_LUT property. Some KMS drivers have no gamma LUT and offer a color
matrix instead: the Apple Silicon display coprocessor exposes the CTM
property of the CRTC and nothing else, and a compositor that wants a
night light there has no other way to get one in hardware.

### Patch102: [`aurora-0003-render-vulkan-add-support-for-split-render-display-devices.patch`](aurora-0003-render-vulkan-add-support-for-split-render-display-devices.patch)

**render/vulkan: add support for split render/display devices**

Some systems have a split render/display architecture: the display
side is managed by a KMS driver and the render side is managed by a
separate Vulkan driver. Figuring out that these two drivers can
work together is not trivial.

### Patch103: [`aurora-0004-render-vulkan-free-drmdevice-in-platform-bus-match-path.patch`](aurora-0004-render-vulkan-free-drmdevice-in-platform-bus-match-path.patch)

**render/vulkan: free drmDevice in platform bus match path**

Free the drmDevice in vulkan_find_drm_phdev() when a matching platform
bus device is found and after each loop iteration to avoid leaking it.

### Patch104: [`aurora-0005-output-management-v1-follow-a-mode-list-that-shrinks.patch`](aurora-0005-output-management-v1-follow-a-mode-list-that-shrinks.patch)

**output-management-v1: follow a mode list that shrinks**

The mode list of an output could only grow for the clients of
wlr-output-management: a mode added after the head was sent is announced,
one that is taken off the list is never retired. Taking one off also had
two worse effects:

### Patch105: [`aurora-0006-backend-drm-pick-up-mode-list-changes-of-connected-outputs.patch`](aurora-0006-backend-drm-pick-up-mode-list-changes-of-connected-outputs.patch)

**backend/drm: pick up mode list changes of connected outputs**

scan_drm_connectors() only acts on connectors which become connected or
disconnected. The mode list of a connector that stays connected was read
once, when the output was created, and a hotplug event that announces a new
one had no effect: wlr_output.modes kept the old modes and the compositor
was not told anything.

### Patch106: [`aurora-0007-output-let-captures-without-cursors-read-a-frame-without-cursor.patch`](aurora-0007-output-let-captures-without-cursors-read-a-frame-without-cursor.patch)

**output: let captures without cursors read a frame without cursor**

On an output that has no plane for the cursor the compositor paints the cursor
into the primary buffer. Screen captures copy that buffer, so the cursor was in
every capture, no matter whether the client had asked for it.
