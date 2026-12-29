%global debug_package %{nil}

%global commit d8e57fe45f9fba040e069ae9514cc74dfb0e30a6
%global shortcommit d8e57fe

Name:           treeland
Version:        0.12.6
Release:        4.20261226git%{shortcommit}%{?dist}.aurora22
Summary:        Wayland compositor for the Deepin desktop environment
License:        (Apache-2.0 OR LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only) AND MIT AND CC0-1.0
URL:            https://github.com/Fedora-Remix-DDE/treeland-enhanced
Source0:        %{url}/archive/%{commit}/treeland-enhanced-%{commit}.tar.gz
Patch0:         https://raw.githubusercontent.com/Fedora-DDE-Remix/Deepin-Desktop-Environment/refs/heads/main/treeland/03-fix-logo-resource-url.patch
# aurora-silicon-dde: brightness on panels with a backlight but no gamma LUT.
# 0001 accepts a backlight write that lands within one hardware step of the
# request (it no longer accepts a brightness sent together with a color
# temperature, despite its file name), 0002 finds the only backlight device,
# 0003 maps the brightness through a perceptual curve.
Patch100:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0001-output-apply-backlight-brightness-without-gamma-lut.patch
Patch101:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0002-backlight-fix-single-backlight-heuristic.patch
Patch102:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0003-backlight-perceptual-curve-on-linear-backlights.patch
# aurora-silicon-dde: square corners on popups and layer surfaces shown again
Patch103:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0004-surface-keep-decoration-radius-when-mapped-again.patch
# aurora-silicon-dde: the Info key (evdev KEY_INFO) in compositor shortcuts
Patch104:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0005-seat-map-xf86info-keysym.patch
# aurora-silicon-dde: magenta lines around a software cursor. 0006 clears the
# rows and the column of a layer buffer that the viewport does not cover,
# 0007 loads the cursor image for the scale of the output that shows it.
Patch105:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0006-renderer-clear-whole-target-on-full-render-region.patch
Patch106:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0007-cursor-load-image-for-the-scale-of-its-output.patch
# aurora-silicon-dde: the dock vanished with a window opacity of 92% or more
Patch107:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0008-renderer-do-not-let-a-border-without-fill-occlude.patch
# aurora-silicon-dde: with fcitx5 a selection made with the mouse vanished in
# Zed, and Shift+Left deleted text
Patch108:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0009-text-input-v3-only-clear-a-preedit-the-client-shows.patch
# aurora-silicon-dde: the menu of a maximized Chrome opened on the screen next
# to it
Patch109:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0010-popup-keep-a-popup-anchored-at-the-output-edge-on-its-output.patch
# aurora-silicon-dde: the compositor crashed, and the session with it, when an
# application updated its cursor right after the pointer had left its window
Patch110:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0011-cursor-disconnect-a-dropped-surface-item.patch
# aurora-silicon-dde: the tooltip of a hidden tray icon was behind the panel
# that shows these icons
Patch111:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0012-dock-preview-show-tooltips-above-the-popups-of-the-dock.patch
# aurora-silicon-dde: the version next to the logo of the login and lock screens
# was above the middle of the logo
Patch112:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0013-lockscreen-center-the-version-next-to-the-logo.patch
# aurora-silicon-dde: the login and lock screens showed the logo of Deepin and
# "45 fedora" on a remix with a name and a logo of its own. Needs Patch112.
Patch113:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0014-lockscreen-show-the-name-and-logo-of-a-fedora-remix.patch
# aurora-silicon-dde: screenshots and recordings contained the cursor on outputs
# without a cursor plane. Needs dde-wlroots 0.20.2-16.*.aurora5, which is linked
# statically; it does not build against an older one.
Patch114:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0015-output-keep-the-cursor-out-of-captures-that-did-not-ask-for-it.patch
# aurora-silicon-dde: Firefox, Thunderbird and other GTK 3 applications opened
# in a tiny window when they were not maximized
Patch115:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0016-surface-send-enter-only-after-a-window-is-mapped.patch
# aurora-silicon-dde: night light on outputs with a color matrix but no gamma
# LUT. Needs the CTM support of dde-wlroots 0.20.2-16.*.aurora2, which is linked
# statically; against a dde-wlroots without it this builds but changes nothing.
Patch201:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0201-output-apply-color-temperature-through-color-matrix.patch
# aurora-silicon-dde: fingerprint or password on the lock screen. Needs the
# fingerprint messages of the patched ddm (0.5.0-20.*.aurora1) at build time;
# at run time the greeter only uses them with a ddm that advertises them, so
# with an unpatched ddm the lock screen keeps asking for the password only.
Patch202:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0101-lockscreen-ask-ddm-for-a-fingerprint-conversation.patch
# aurora-silicon-dde: the lock screen shows texts of its own for the
# fingerprint reader instead of the messages of PAM. Needs Patch202.
Patch203:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0102-lockscreen-show-own-texts-for-the-fingerprint-reader.patch
# aurora-silicon-dde: follow a mode list that changes in a running session, like
# the one of the internal panel when the notch is hidden or shown. Needs
# dde-wlroots 0.20.2-16.*.aurora4, which reports the change; it is linked
# statically. Against an older one this builds but changes nothing.
Patch301:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0301-output-choose-the-mode-again-when-the-mode-list-changes.patch
# aurora-silicon-dde: a transient white point next to the color temperature of
# an output, set through treeland_output_white_point_manager_v1. The
# compositor shows the warmer of the two. Used by aurora-dde-whitepoint, which
# follows the ambient light sensor. Needs Patch201. This is the patch of
# staging/whitepoint with one hunk moved to apply after Patch301.
Patch401:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0401-output-transient-white-point.patch
# aurora-silicon-dde: the lock screen keeps the fingerprint reader listening
# while an output is lit and leaves the limits to ddm. Needs Patch203 and the
# messages of ddm .aurora4.
Patch402:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/treeland/aurora-0103-lockscreen-keep-the-fingerprint-reader-listening.patch

Provides:       bundled(waylib) = 0.6.13

BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  ninja-build
BuildRequires:  dbus-daemon
BuildRequires:  extra-cmake-modules
BuildRequires:  cmake(Qt6Core)
BuildRequires:  cmake(Qt6DBus)
BuildRequires:  cmake(Qt6Gui)
BuildRequires:  cmake(Qt6Qml)
BuildRequires:  cmake(Qt6Quick)
BuildRequires:  pkgconfig(Qt6Quick) >= 6.12
BuildRequires:  cmake(Qt6QuickControls2)
BuildRequires:  cmake(Qt6ShaderTools)
BuildRequires:  cmake(Qt6Concurrent)
BuildRequires:  cmake(Qt6RemoteObjects)
BuildRequires:  cmake(Qt6HttpServer)
BuildRequires:  cmake(Qt6WebSockets)
BuildRequires:  cmake(Qt6Network)
BuildRequires:  cmake(Qt6Test)
BuildRequires:  cmake(Qt6QuickTest)
BuildRequires:  cmake(Qt6LinguistTools)
BuildRequires:  cmake(Qt6WaylandClient)
BuildRequires:  cmake(Qt6WaylandClientPrivate)
BuildRequires:  cmake(Qt6QuickPrivate)
BuildRequires:  cmake(Qt6GuiPrivate)
BuildRequires:  cmake(Qt6CorePrivate)
BuildRequires:  cmake(Qt6QuickTemplates2Private)
BuildRequires:  cmake(Dtk6Core)
BuildRequires:  cmake(Dtk6Declarative)
BuildRequires:  cmake(Dtk6SystemSettings)
BuildRequires:  cmake(DDM) >= 0.5.0
BuildRequires:  ddm-devel(fingerprint-unlock) >= 2
BuildRequires:  pkgconfig(dde-wlroots) >= 0.20.2
BuildRequires:  dde-wlroots-devel >= 0.20.2-16.20261225git48a2276%{?dist}.aurora5
BuildRequires:  cmake(TreelandProtocols) >= 0.9.0
BuildRequires:  pkgconfig(libseat) >= 0.2.0
BuildRequires:  pkgconfig(libudev)
BuildRequires:  pkgconfig(udev)
BuildRequires:  pkgconfig(libdrm)
BuildRequires:  pkgconfig(libinput)
BuildRequires:  pkgconfig(xkbcommon)
BuildRequires:  pkgconfig(pixman-1)
BuildRequires:  pkgconfig(wayland-server)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(xcb)
BuildRequires:  pkgconfig(xcb-randr)
BuildRequires:  pkgconfig(xcb-errors)
BuildRequires:  pkgconfig(xcb-dri3)
BuildRequires:  pkgconfig(xcb-present)
BuildRequires:  pkgconfig(xcb-render)
BuildRequires:  pkgconfig(xcb-renderutil)
BuildRequires:  pkgconfig(xcb-shm)
BuildRequires:  pkgconfig(xcb-xfixes)
BuildRequires:  pkgconfig(xcb-xinput)
BuildRequires:  pkgconfig(xcb-composite)
BuildRequires:  pkgconfig(xcb-ewmh)
BuildRequires:  pkgconfig(xcb-icccm)
BuildRequires:  pkgconfig(xcb-res)
BuildRequires:  pkgconfig(xcb-shape)
BuildRequires:  pkgconfig(xwayland)
BuildRequires:  pkgconfig(wayland-protocols)
BuildRequires:  pkgconfig(egl)
BuildRequires:  pkgconfig(glesv2)
BuildRequires:  pkgconfig(gbm)
BuildRequires:  pkgconfig(vulkan)
BuildRequires:  mpv-devel
BuildRequires:  pkgconfig(systemd)
BuildRequires:  glslang
BuildRequires:  pkgconfig(libliftoff)
BuildRequires:  libdisplay-info-devel
BuildRequires:  pkgconfig(hwdata)
BuildRequires:  hwdata
BuildRequires:  pkgconfig(lcms2)
BuildRequires:  pkgconfig(xau)
BuildRequires:  pkgconfig(pam)
BuildRequires:  pkgconfig(libsystemd)
BuildRequires:  pkgconfig(wlr-protocols)
BuildRequires:  systemd-devel
BuildRequires:  pam-devel
BuildRequires:  libXau-devel
BuildRequires:  wayland-devel
BuildRequires:  wayland-protocols-devel
BuildRequires:  mesa-libgbm-devel
BuildRequires:  libdrm-devel
BuildRequires:  libinput-devel
BuildRequires:  libxkbcommon-devel
BuildRequires:  pixman-devel
BuildRequires:  vulkan-loader-devel
BuildRequires:  lcms2-devel
BuildRequires:  libliftoff-devel

Requires:       ddm
Requires:       dde-seatd
Requires:       /usr/bin/Xwayland
Requires:       dde-session
Requires:       deepin-wayland-protocols
Requires:       treeland-protocols
Requires:       qt6-qt5compat

%description
Treeland is the Wayland compositor and window manager of the Deepin desktop
environment.  It integrates with DDM for the greeter and lock screen.

%prep
%autosetup -n treeland-enhanced-%{commit} -p1

%build
%cmake -GNinja \
  -DWITH_SUBMODULE_WAYLIB=ON \
  -DDISABLE_DDM=OFF \
  -DDISABLE_XWAYLAND=OFF \
  -DTREELAND_FETCH_DDE_WLROOTS=OFF \
  -DEXT_SESSION_LOCK_V1=ON \
  -DBUILD_TESTING=OFF \
  -DBUILD_TREELAND_EXAMPLES=OFF
%cmake_build

%install
%cmake_install

%check
# Color temperature to color matrix conversion (Patch201) and how a white
# point combines with it (Patch401). Header-only, so it is built on its own
# instead of enabling the whole test suite.
pushd tests/test_output_color
$(pkg-config --variable=libexecdir Qt6Core)/moc main.cpp -o main.moc
%{__cxx} %{optflags} -std=c++20 -fPIC -I. -I../../src/output \
    $(pkg-config --cflags Qt6Test) -o test_output_color main.cpp \
    %{?build_ldflags} $(pkg-config --libs Qt6Test)
QT_QPA_PLATFORM=offscreen ./test_output_color
popd

%files
%license LICENSES/
%doc README.md
%{_bindir}/treeland
%{_bindir}/treeland-debug
%{_bindir}/treeland.sh
%{_bindir}/treeland-user-wrapper
%{_bindir}/treeland-wallpaper-factory
%{_libexecdir}/treeland-screensaver
%{_libexecdir}/treeland-sd
%{_libexecdir}/treeland-session-helper
%{_libexecdir}/treeland-xwayland
%{_prefix}/lib/udev/treeland-backlight-helper
%{_udevrulesdir}/90-treeland-backlight.rules
%{_libdir}/libtreeland.so.0*
%{_libdir}/libtreeland-protocol-capture-v1.so.0*
%{_libdir}/libwaylibserver.so.0*
%{_libdir}/treeland/plugins/liblockscreen.so
%{_libdir}/treeland/plugins/libmultitaskview.so
%{_datadir}/treeland/
%{_datadir}/wayland-sessions/treeland.desktop
%{_datadir}/wayland-sessions/treeland-user.desktop
%{_datadir}/dsg/configs/org.deepin.dde.treeland/
%{_datadir}/dbus-1/interfaces/org.freedesktop.ScreenSaver.xml
%{_datadir}/polkit-1/actions/org.deepin.dde.treeland-debug.policy
%{_datadir}/dbus-1/system.d/org.deepin.compositor1.conf
%{_unitdir}/treeland.service
%{_unitdir}/user@.service.d/treeland.conf
%{_userunitdir}/treeland.service
%{_userunitdir}/treeland.service.d/xwayland.conf
%{_userunitdir}/treeland-session-helper.service
%{_userunitdir}/treeland-screensaver.service
%{_userunitdir}/treeland-sd.socket
%{_userunitdir}/treeland-sd.service
%{_userunitdir}/treeland-xwayland.socket
%{_userunitdir}/treeland-xwayland.service
%{_userunitdir}/treeland-session-shutdown.service
%{_userunitdir}/dde-session-pre.target.wants/treeland-sd.service
%{_userunitdir}/dde-session-pre.target.wants/treeland-sd.socket
%{_userunitdir}/dde-session-pre.target.wants/treeland-xwayland.service
%{_userunitdir}/dde-session-pre.target.wants/treeland-xwayland.socket
%{_userunitdir}/dde-session-pre.target.wants/treeland.service
%{_userunitdir}/dde-session-shutdown.target.wants/treeland-session-shutdown.service
%{_userunitdir}/treeland.service.wants/
%{_datadir}/bash-completion/completions/treeland-debug
%{_datadir}/zsh/site-functions/_treeland-debug
%{_datadir}/fish/vendor_completions.d/treeland-debug.fish
%{_datadir}/bash-completion/completions/treeland-debug-categories.txt
%{_datadir}/zsh/site-functions/treeland-debug-categories.txt
%{_datadir}/fish/vendor_completions.d/treeland-debug-categories.txt

%post
%systemd_post treeland.service
%systemd_user_post treeland.service treeland-sd.socket treeland-xwayland.socket

%preun
%systemd_preun treeland.service
%systemd_user_preun treeland.service treeland-sd.socket treeland-xwayland.socket

# No %postun restart: Treeland is the running Wayland compositor.
# Replacing the binary is sufficient for the next session; restarting it
# would tear down the user's whole desktop.  This matches debian/rules:
#   dh_installsystemd --no-start --no-stop-on-upgrade

%changelog
* Tue Dec 29 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora22
- Login and lock screens: look for the logo of the remix in every size of
  hicolor, also as XPM, and keep a plain backslash in its name.

* Tue Dec 29 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora21
- Send wl_surface.enter only after a window is mapped. Firefox, Thunderbird and
  other GTK 3 applications opened in a tiny window when they were not maximized.

* Tue Dec 29 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora20
- Screenshots and recordings that do not ask for the cursor no longer contain it
  on outputs without a cursor plane. Build against dde-wlroots
  0.20.2-16.aurora5.

* Tue Dec 29 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora19
- Login and lock screens: show the name, version and logo that a remix of Fedora
  has in os-release instead of the logo of Deepin and "45 fedora".

* Tue Dec 29 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora18
- Login and lock screens: center the version next to the logo of the
  distribution.

* Tue Dec 29 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora17
- Renderer: decide from the fill alone whether a rectangle is opaque, and drop
  the mark when the fill stops being opaque.
- Popups: only an anchor on the right or bottom edge is moved inside of its
  rect. A centered anchor on the border of two screens chose the wrong one.
- Mode list changes: when the output refuses the new mode, restore the old
  geometry and try again with the next change of the configuration. Build
  against dde-wlroots 0.20.2-16.aurora4.

* Tue Dec 29 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora16
- Dock: the tooltip of an icon in the panel of hidden tray icons is shown above
  the panel. For the icons of the second row it was behind it.

* Sun Dec 27 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora15
- Cursor: fix a crash of the compositor when an application updates its cursor
  surface right after the compositor stopped showing it, for example because
  another window appeared under the pointer.

* Sun Dec 27 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora14
- Popups: a menu whose button ends at the edge of the screen stays on that
  screen. The main menu of a maximized Chrome opened on the screen to its
  right.

* Sun Dec 27 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora13
- Input method: an empty preedit is only sent to clear composing text that the
  application shows. With fcitx5 one followed every cursor movement, and in
  Zed it dropped the selection made with the mouse and let Shift+Left delete
  text.

* Sun Dec 27 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora12
- Renderer: a border without a fill no longer hides what is inside it. In the
  dark theme the dock vanished with a window opacity of 92% or more, because
  its border became opaque there.

* Sun Dec 27 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora11
- Lock screen: the fingerprint reader listens for as long as the screen is
  lit, and again when it is switched on.  It used to stop for good after about
  five minutes, also with nobody there.
- Lock screen: the limits are those of ddm and the reader.  A reader that is
  busy is tried again, and a password that is due has its own hint.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora10
- Night light through the color matrix: the first color request of an output
  object is always committed. An output that left copy mode could keep the
  matrix it had before, because the new object took the output for neutral.
- Night light through the color matrix: an output of a secondary GPU is not
  taken for one with a color matrix. The DRM backend passes every test commit
  there, and each night light step failed afterwards.
- White point: an output that leaves copy mode starts with the white point of
  the session instead of waiting for the next change of it.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora9
- Lock screen: say "Too many attempts" when the fingerprint reader gave up.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora8
- Lock screen: stable, translatable hints for the fingerprint reader instead
  of the PAM messages, which changed with every touch.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora7
- Unified build: .aurora6 plus the two changes that lived in variants of
  .aurora5.ctm1.
- Follow a mode list that changes while an output stays connected, so that
  hiding or showing the notch area of the internal panel takes effect in the
  running session (.aurora5.ctm1.notch1). Build against dde-wlroots
  0.20.2-16.aurora3, which reports the change.
- Add a transient white point for the outputs, set through the new
  treeland_output_white_point_manager_v1 protocol and shown together with
  the color temperature (.aurora5.ctm1.wp1). For aurora-dde-whitepoint.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora6
- Combined build: the night light through the color matrix of .aurora5.ctm1
  (unchanged, against dde-wlroots 0.20.2-16.aurora2) together with the
  lock screen fingerprint of .aurora4.fp1, on top of the cursor fixes of
  .aurora5.
- Experimental: ask ddm for a fingerprint conversation while the lock screen
  of an open session is shown, next to the unchanged password check.  Only
  used with a ddm that advertises the fingerprint capability; the login
  screen keeps asking for the password only.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora5.ctm1
- Apply the color temperature of an output through the color matrix (the
  CTM property of the CRTC) when it has no gamma LUT, so that the night
  light works on the built-in panel of Apple Silicon laptops. A request
  with a color temperature, alone or together with a brightness, is applied
  in full there instead of being rejected as unsupported. Outputs with a
  gamma LUT, and outputs with neither, behave as before.
- Build against dde-wlroots 0.20.2-16.aurora2, which also lets the Vulkan
  renderer find the GPU on split render/display hardware.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora5
- Clear the whole render target when the render region is full. With
  damage tracking, the clear of a preserved target was limited to the
  viewport, which is smaller than a layer buffer whose size is not a whole
  number of pixels. The uncleared rows and column showed as lines around
  a cursor composited in software (magenta on Apple Silicon) on an output
  with a smaller scale than the largest one.
- Load the cursor image for the scale of the output that shows it instead
  of the largest scale of all outputs, so the cursor is no longer scaled
  down on the other outputs.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.12.6-4.20261226gitd8e57fe.aurora4
- Keep the corner radius of a treeland-decoration context when its
  wl_surface is mapped again. The initial sync of the deprecated
  personalization protocol ran after the decoration adapter and reset the
  radius, so popups and layer surfaces (the windowed launcher, the OSD)
  had square corners, with border, content and background blur drawn on
  the whole rectangle, from the second time they were shown.
- Map the XF86Info keysym (evdev KEY_INFO) to Qt::Key_Info in the seat,
  since the keysym table of Qt has no entry for it; a shortcut bound to
  "Info" can now be triggered.
- Reduce the backlight patch (aurora-0001): a request that carries both a
  brightness and a color temperature for an output without a gamma LUT is
  rejected as unsupported again, as in the unpatched compositor, instead of
  being applied in part. The one hardware step tolerance on the backlight
  write is kept.

* Sat Dec 26 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-4.20261226gitd8e57fe
- Rebase onto upstream Treeland 5cdc6ef05 (11 upstream commits): merge
  force-render damage handling and scene-range tests, adapt all output
  commit-job callbacks to the three-argument totalState signature and finish
  the output state after after-commit jobs, follow upstream output-group
  migration/invalidate ordering before creating mirrors, and adopt the
  upstream XWayland allowed-actions wlroots API (requires
  dde-wlroots-devel >= 0.20.2-16), capture snapshot tracker, session-stop
  shutdown behavior and user@.service.d/treeland.conf drop-in.
- Fold the Vulkan DMA-BUF texture modifier max-extent filter into the
  feat(vulkan) commit. Query each advertised texture modifier with the same
  Vulkan image parameters dde-wlroots uses for DMA-BUF import (external
  DMA-BUF memory, DRM format modifier, SAMPLED|TRANSFER_SRC usage, and the
  mutable-sRGB format list with non-mutable fallback), require IMPORTABLE,
  and drop only modifiers strictly dominated in both width and height by
  another modifier of the same format. Keep every maximal modifier so
  clients cannot pick a modifier rejected for larger buffers, without
  GPU-specific special cases. Add test_vulkan_modifiers covering the real
  advertised maximal set, idempotence and YUV exclusion.
- Skip shutting-down sessions when fanning out XSettings scale updates so a
  queued apply() cannot race XWayland teardown and raise SIGPIPE during
  logout/relogin; fixes the intermittent test_session_isolation timeout.
- Validation: 110-test serial CTest passed (2 DRM tests skipped) across full
  runs; QML damage GLES2/Vulkan default and WAYLIB_DAMAGE=off, effects,
  Vulkan validation/sync validation, security invariants, headless
  renderer/fallback/failure-path startup and upstream-update/XWayland
  regressions all passed. No real DRM/KMS hardware or host desktop restart
  was performed; no COPR build submitted for this revision.

* Fri Dec 25 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-3.20261225git431a1b0
- Harden client-triggered Wayland protocol resource lifetimes:
  track non-owning wl_resource references with WlResourceDestroyWatcher in
  keyboard-state-notify, input-manager, dde-shell, wallpaper and
  personalization objects; ignore detached objects and skip them in lookup.
- Assign wallpaper surfaces a real wlroots role object, destroy layer-shell
  extension objects with their wl_surface, reject invalid capture masks with
  source_failed(other), and guard capture selector/context lookups.
- Ignore text-input-v1 activation on bare surfaces or seats without WSeat
  instead of asserting, and fall back safely for xdg popups without a parent
  wrapper.
- Extend protocol tests for seat release, surface destruction, wallpaper role
  lifecycle, invalid masks, bare text-input surfaces and extension cleanup.
- Local/CI validation passed on GLES2 and Vulkan (110/110 CTest, Werror build,
  Vulkan validation/sync validation, headless startup); no render hot path
  changes.

* Fri Dec 25 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-2.20261225git803c90a
- Merge the pointer implicit-grab fix and cursor enter-serial validation into
  one seat commit.
- Harden the Vulkan/QRhi and QML paths without reintroducing the
  unknownSamples or render-node damage regressions: treat signaled frame-fence
  SYNC_FD exports (-1) as complete, retain caller-owned capture buffers through
  deferred Vulkan retirement, match Qt/wlroots device and queue state before
  barriers, report the exact enabled instance extensions, fail closed on
  software/GPU renderer conflicts and 10-bit copy mismatches, keep QPointer
  context on blitter callbacks, and cache the damage clear pipeline by
  serialized render-pass format.
- Render client-controlled titles and appIds as plain text, validate and bound
  appId configuration caches, avoid the DTK Vulkan mask crash path in the lock
  screen hint label, and connect sceneGraphError for all renderer backends.
- Rebuild against dde-wlroots 0.20.2-15 (295b0b6).

* Fri Dec 25 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-1.20261225git8cd305b
- Restore the verified pre-audit Treeland tree and amend the
  CursorTextureProvider sampling crash fix into the Vulkan backend commit:
  hasTexture() forwards through the cursor surface proxy, stale proxies are
  cleared when switching back to image cursors, and prepareTextureSampling()
  validates and caches the effective QSGTexture, QRhiTexture and wlroots
  texture before dereferencing them.
- Drop the section 40 Vulkan specification/damage rewrite and its associated
  QML changes, which introduced desktop first-frame rendering regressions.
- Rebuild against dde-wlroots 0.20.2-14 (ca4ef69).

* Thu Dec 24 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-2.20261224gitb446bce
- Revert the unknownSamples fail-closed regression so output passes with
  custom QSGRenderNodes are not abandoned (restoring wallpaper, Xwayland
  and shell rendering), and restore arbitrary QSGRenderNode backdrop
  damage classification.
- Report the exact wlroots-enabled instance extensions to the adopted
  QVulkanInstance, release retired capture targets on failure paths,
  complete splash-skip handling for unavailable configs, and add output
  pass and backdrop regression tests.
- Rebuild against dde-wlroots 0.20.2-13.

* Thu Dec 24 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-1.20261224git9071648
- Fix the host Treeland crash in WOutputRenderWindow::prepareTextureSampling:
  CursorTextureProvider now forwards the virtual hasTexture() to its proxy
  and sampling preparation null-checks the effective texture, rhiTexture
  and qwTexture.
- Harden Vulkan/QRhi ownership, sync-fence, buffer-retirement and
  render-target lifecycle handling; validate Qt/wlroots device and queue
  consistency; fix the damaged backdrop node, pipeline cache and
  WRenderBufferBlitter callback lifetime.
- Force PlainText for client titles/appIds, validate appId before DConfig
  subpaths and cap config caches, replace the lockscreen DTK
  FloatingPanel/ItemViewport Vulkan crash path, align liquidglass UBOs
  and shader edge guards, validate conflicting renderer environment
  combinations, and document/require qt6-qt5compat.
- Rebuild against dde-wlroots 0.20.2-12 with the Vulkan specification and
  synchronization fixes.

* Thu Dec 24 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-0.20261224git4809351
- Filter Vulkan DMA-BUF modifiers whose max extent cannot import large
  clients, and reject stale surface buffers after a failed import so
  oversized Thorium windows no longer corrupt the screen.
- Preserve wl_pointer implicit grabs across hover target changes and
  validate cursor-shape/set_cursor requests against the latest enter
  serial, fixing cursor desynchronization and dropped releases.

* Thu Dec 24 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-0.20261224gite77dfcb
- Rebase onto upstream Treeland master 50a0a7cb6. Adopt the upstream
  text-input focus lifecycle, persistent input popup reparenting,
  F_CursorRect-gated popup placement and IM candidate panel repositioning.
- Adopt the shared protocol/integration test helpers and single-output
  startup seeding, and keep the local input-method key routing, session
  recovery, cross-screen caret tracking and treeland-debug log streaming.

* Wed Dec 23 2026 mozixun <mozixun@fedoraproject.org> - 0.12.6-0.20261223git7726490
- Rebase onto Treeland 0.12.6 and use its Qt Quick damage tracking and output
  scheduling, with QRhi adaptations for Qt 6.12.
- Keep native GLES2 rendering, explicit Vulkan support and automatic
  renderer selection. Fix nested Vulkan layers and frame cleanup.
- Retain multi-output rollback, IME reconnect handling, the Launchpad
  wallpaper cache and backdrop reuse for unchanged samples.

* Sun Dec 20 2026 mozixun <mozixun@fedoraproject.org> - 0.12.5-52.20261220git90667b0
- Final audit release: source tree is unchanged from release 51 (90667b0).
  Reconfirmed Qt 6.12.1 QML damage optimizations, multi-output/mirror/recovery
  paths, and 100/125/150/175/200/300% scaling in the automated and COPR
  verification pipeline.

* Sun Dec 20 2026 mozixun <mozixun@fedoraproject.org> - 0.12.5-51.20261220git90667b0
- Broaden Qt 6.12 partial-update coverage for curve fills/strokes (including
  cosmetic/expanding strokes, miter joins, anisotropic scaling and curve-glyph
  outlines), derived standard materials, self-notifying dynamic textures,
  opaque QML rectangles and opaque standard textures; omit depth-stencil from
  unclipped GLES2 and Vulkan targets, add native scissored clears and
  damage-aware batch/culling with non-blocking GLES2 command submission.

* Sun Dec 20 2026 mozixun <mozixun@fedoraproject.org> - 0.12.5-50.20261220git5650caf
- Skip automatic Vulkan selection on NVIDIA devices reporting a Vulkan API
  version below 1.3, covering proprietary and Nouveau/NVK drivers. Keep
  explicit backend overrides available.

* Sat Dec 19 2026 mozixun <mozixun@fedoraproject.org> - 0.12.5-49.20261218gitf49cb8e
- Track f49cb8e after separating the Vulkan backend from the default
  renderer policy. The source tree is identical to release 48.

* Fri Dec 18 2026 mozixun <mozixun@fedoraproject.org> - 0.12.5-48.20261218git5a4bc94
- Rebase the enhanced compositor on Treeland 0.12.5 (596e8d214).
- Select Vulkan or GLES2 rendering and partial redraws at runtime.
- Keep mirror source changes and output updates consistent across displays.
- Include the upstream backlight rule and udev helper.

* Fri Dec 18 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-47.20261218gitb8595c9
- Rebuild b8595c9 against dde-wlroots-devel >= 0.20.2-11 (ca4ef69).

* Fri Dec 18 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-46.20261218gitb8595c9
- Track treeland-enhanced b8595c9.
- Use private GLES2 backdrop textures to prevent freezes when resizing
  fractionally scaled outputs with wide blur regions.
- Reject failed configurations once and roll back partially applied
  layouts on both GLES2 and Vulkan.
- Require dde-wlroots-devel >= 0.20.2-10 for per-client output modes
  when re-enabling a display.

* Thu Dec 17 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-45.20261217gitaadade4
- Track treeland-enhanced aadade4.
- Enable damage-based Qt Quick redraws by default on Vulkan and GLES2.
  Set WAYLIB_DAMAGE=off to force full redraws.
- Track output commits and buffer repairs separately. Recover failed
  imports and plane assignments without publishing stale mirror frames.

* Wed Dec 16 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-44.20261216gitc20ca71
- Track treeland-enhanced c20ca71.
- Fix a compositor abort when leaving Show Desktop with an unmapped modal
  dialog. Minimize only participating windows and recheck activation after
  synchronous focus changes.

* Sun Dec 13 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-43.20261213git49c0ddc
- Track treeland-enhanced 49c0ddc.
- Build the synchronous finish fallback unconditionally; the Vulkan renderer
  targets Qt 6.12 and no longer carries Qt 6.11 code paths.
- Pipeline Vulkan scanout with a per-frame DRM fence: export the Qt Quick
  frame semaphore as a sync_file, import it into a wlroots timeline and attach
  it to the output commit instead of waiting the whole GPU queue in
  QRhi::finish().
- Fence cursor and accepted hardware-layer planes with the same timeline.
- Keep the synchronous queue wait as a fallback for state-only frames, cursor
  content on outputs without cursor in-fence support, and any frame that fails
  the one-time wlr_output_test_state self-test.
- Require dde-wlroots-devel >= 0.20.2-9 for the cursor/layer fence API.

* Sat Dec 12 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-41.20261212gitdfb12512
- Rebuild against Qt 6.12.

* Sat Dec 12 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-40.20261212git5a5de91
- Track treeland-enhanced dfb12512.
- Animate the restore of an initially-maximized XdgToplevel: snapshot the
  maximized content, let the client choose its normal size, and start the
  geometry animation from the committed rect. A serial-guarded fallback lands
  the state if the client never commits; wrapper implicit sizing stays intact
  so later interactive resizes keep following the surface item.

* Sat Dec 12 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-39.20261212git5d9ceb5
- Track treeland-enhanced 5d9ceb5.
- Add a compositor-side interactive resize band for client-side decorated
  toplevels. Chromium's CSD edge hit-test stops after an initially-maximized
  restore; the band activates in the decoration shadow and keeps the window
  resizable while SSD windows keep their existing Decoration.qml band.

* Sat Dec 12 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-38.20261212gitab2dd4f
- Track treeland-enhanced ab2dd4f.
- Clear the prelaunch splash restore rect when converting the splash wrapper
  to a toplevel. A Wayland client that maps maximized no longer restores to
  the splash/work-area size, which could leave no on-screen edge to resize.

* Fri Dec 11 2026 mozixun <mozixun@fedoraproject.org> - 0.12.4-37.20261211git9b1db35
- Track treeland-enhanced 9b1db35, rebased onto upstream treeland 0.12.4
  (f7a395844).
- Constrain XdgPopup through the upstream xdg_positioner unconstrain path;
  keep the input-method placement parent and the X11/input-method popup edge
  clamp.
- Adopt touchpad workspace swipe phases and the multitask-view Alt+`
  shortcut fix.
- Drop the quick-launchpad personalization compat now that dde-launchpad
  6.3.0 and DTK 6.7.56 use treeland-decoration.

* Fri Dec 11 2026 mozixun <mozixun@fedoraproject.org> - 0.12.3-36.20261211git9d44673
- Track treeland-enhanced 9d44673.
- Reset the treeland-sd Wayland socket activation failure counter after a
  successful activation, so a later transient failure starts a fresh fast
  retry window instead of inheriting the 5s backoff.

* Fri Dec 11 2026 mozixun <mozixun@fedoraproject.org> - 0.12.3-35.20261211git4b59ce1
- Track treeland-enhanced 4b59ce1.
- Validate client capture copy buffers against the crop size before writing.
- Bound the blur region rectangles exposed to QML.
- Install deferred DRM cursor buffers before the output commit and recreate
  cursor swapchains when their format changes.
- Restore the treeland.sh subprocess preflight for the VirtualBox EGL crash.
- Force the initial suspended input-method state for background sessions and
  keep retrying an unaccepted Wayland socket instead of publishing it.
- Cache negative XWayland window-type reads, guard the drag release seat
  lifetime, and keep the initial placement retryable until a surface item
  exists.
- Keep DISABLE_XWAYLAND builds compiling.

* Fri Dec 11 2026 mozixun <mozixun@fedoraproject.org> - 0.12.3-34.20261211gitbb1bde1
- Track treeland-enhanced bb1bde1.
- Fix the Vulkan hardware cursor fast path.  On DRM,
  wlr_output_impl.move_cursor() only records the new cursor position; the
  cursor plane is programmed by the next output commit.  The fast path
  returned success without scheduling that commit, so on an otherwise static
  screen the cursor was only updated when some unrelated content frame
  committed, which made the hardware cursor stutter badly.
- A cursor-plane move now schedules a state-only output commit, and a
  deferred cursor buffer commit forces a state-only commit even when the
  frame has no main scene buffer.

* Thu Dec 10 2026 mozixun <mozixun@fedoraproject.org> - 0.12.3-33.20261210gitb19f44c
- Track treeland-enhanced b19f44c, rebased onto linuxdeepin/treeland master
  826214e45.
- Adopt upstream X11 override-redirect client placement, the output placement
  tracker, mirror-primary delegation and ext-image-copy-capture offscreen
  rendering.
- Keep the local Vulkan backend on the upstream WBufferRenderer
  beginRender(wlr_buffer*) / beginRenderImpl() / isSceneDirty() interfaces.
- Keep the input-method session isolation, X11 scene-stack mirroring,
  automatic toplevel centering, partial blur regions, VT CRTC resync,
  fractional DPI and drag-icon lifecycle fixes.
- Require dde-wlroots-devel >= 0.20.2-8 for the capture pause/resume APIs used
  by 0.12.3.
- Install the new treeland-debug log-category completion files.

* Thu Dec 10 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-32.20261210gite4697ef
- Track treeland-enhanced e4697ef, with the drag icon lifecycle fix folded
  into the pointer-drag commit.
- Follow wlr_drag_icon::events.destroy instead of the client icon
  wl_surface lifetime, so the compositor removes the drag thumbnail when
  the drag ends even if an XWayland target leaves the source surface alive.
- Hide the drag surface item when no surface is attached, and keep
  DragController's start-only requestDrag contract separate from the
  cursor's drag-surface notification.  This avoids invoking DragController
  after wlr_drag is gone and prevents the drag-thumbnail residue without
  synthesizing dnd_finished or destroying the data source.

* Tue Dec 08 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-31.20261208git6d16679
- Expose the committed ext-background-effect-v1 blur region from
  WSurfaceItem as clipped, surface-local rectangles plus a full-surface
  flag.  The raw region is kept so a surface resize can re-clip, and a
  region outside the surface no longer enables blur.
- Mask the finished blur/glass output inside the RenderBufferBlitter
  content instead of wrapping the blitter in a QML layer, so the backdrop
  copy stays in the main WBufferRenderer on GLES2 and Vulkan.  A region
  covering the whole surface skips the mask and keeps the old behavior.
- The ext-background-effect-v1 protocol test now covers partial,
  multi-rect, negative-origin, out-of-surface, empty, full-surface and
  rapid updates in headless and nested Wayland modes under pixman, GLES2
  and Vulkan; ctest passes 93/93.

* Tue Dec 08 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-30.20261208gita2f5591
- Rebase treeland-enhanced onto linuxdeepin/treeland master
  bbaf294f4 and keep all local Vulkan, input-method, placement and
  XWayland work as rewritten commits on top.
- Keep the fractional XSETTINGS DPI fix instead of upstream's
  qRound-only Gdk/WindowScalingFactor change: Electron/Chromium on
  X11/XWayland use Gdk/WindowScalingFactor times Gdk/UnscaledDPI, so
  the integer window scale must stay qFloor while Gdk/UnscaledDPI
  carries the fractional part.  Upstream qRound alone selects 2.0x at
  150% instead of 1.5x.
- Resolve the output/placement rebase against upstream's exclusive-zone
  and top-edge titlebar fixes while preserving the local XWayland
  popup and automatic-placement behavior.
- Make test_session_isolation enable the prelaunch splash explicitly,
  since the global switch is now off by default; ctest passes 93/93.

* Mon Dec 07 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-29.20261207gitc158ca8
- Squash the Vulkan render-target/depth hardening into the main
  "feat(vulkan): enhance the Vulkan backend" commit.  The source tree is
  identical to release 28; only the commit history and packaged commit
  metadata change.
- Rebuild against dde-wlroots 0.20.2-7, which aligns the Vulkan
  first-acquire/readback layouts with the Vulkan specification, avoids
  the FOREIGN ownership round-trip for internal render-buffer textures,
  and clears the two-pass blend image on first use.
- Release 28's COPR build was canceled; this release supersedes 28.

* Mon Dec 07 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-28.20261207git283b6dc
- Rebuild against dde-wlroots 0.20.2-7, which aligns the Vulkan
  first-acquire/readback layouts with the Vulkan specification, avoids
  the FOREIGN ownership round-trip for internal render-buffer textures,
  and clears the two-pass blend image on first use.
- No treeland source change; this release keeps treeland-enhanced
  283b6dc and supersedes 27.

* Mon Dec 07 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-27.20261207git283b6dc
- Track treeland-enhanced 283b6dc.  Harden the Vulkan render-target
  lifecycle and reduce per-output depth memory.
- Invalidate every cached BufferData when a swapchain is replaced, so
  QRhi image views are destroyed while the old wlroots VkImages are
  still alive; this also covers format-only changes that do not call
  setSize().
- Share one depth-stencil attachment between the main, preserve and
  backdrop targets, and rebuild a cached target when Qt's 2D depth usage
  changes.  A single-source blitter now runs without a depth attachment.
- Accept sampled-only canvas images for the direct backdrop path; keep
  the copy path fail-closed when neither transfer nor sampling is
  available.
- Drain Vulkan retirements after the swap jobs once the frame has
  completed, disable cursor-renderer buffer caching, and fail fast on
  Qt/wlroots renderer mismatches or RHI initialization errors.
- This release supersedes 26.

* Mon Dec 07 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-26.20261207git44a2fbf
- Track treeland-enhanced 44a2fbf.  Fix fcitx5 candidate-window placement
  in XWayland applications at fractional scaling.
- A parentless override-redirect X11 window (the XCB input window fcitx5
  creates with _NET_WM_WINDOW_TYPE_COMBO) was treated as an automatic
  toplevel and centered on the output.  Treat it as client-positioned,
  follow its implicitPosition() when it moves, and never echo scene
  coordinates back as an X11 configure.
- Popups that do have an X11 parent keep the parent-relative anchor, so
  X11 menus and tooltips are unchanged.  At 125% a candidate window at
  X11 root coordinates 45,162 is now rendered at scene 36,129.6, i.e.
  physical 45,162 instead of the output center.
- This release supersedes 25.

* Mon Dec 07 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-25.20261207gita0232e92
- Track treeland-enhanced a0232e92.  Fix XWayland initial placement at
  fractional scaling: convert the client position after surfaceSizeRatio
  has been initialized, so a physical X11 position is not stored as
  logical and scaled a second time.
- Honor ICCCM USPosition/PPosition and ConfigureRequest position flags
  instead of treating any non-zero creation coordinate as an explicit
  position; fully positionless windows now stay on the automatic
  centering path.  Preserve fractional scene coordinates and defer
  initial placement while a window is still below its minimum size.
- Preserve the current X11 position when replying to a ConfigureRequest
  before the first placement, and keep finite maximum-size hints.
- This release supersedes 24.

* Sun Dec 06 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-24.20261206git0ee66a2c8
- Restore the clean treeland-enhanced snapshot at 0ee66a2c8 after
  mistakenly shipping the 93e498fd7 key-repeat change.
- 93e498fd7 advertised wl_keyboard repeat_info rate 0 and sent repeated
  pressed events, which disabled client-side repeat for Chromium, Qt,
  XWayland and input methods.  Restore the original architecture: clients
  repeat from repeat_info, while WSeat keeps its Qt-side repeat timer only
  for compositor shortcuts.
- This release supersedes 23 and restores long-press key repeat.

* Sun Dec 06 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-23.20261206git93e498fd7
- Track treeland-enhanced 93e498fd7.  WSeat now owns client-visible key
  repeat: it keeps the configured rate/delay, advertises a zero repeat
  rate to keyboard clients so Chromium/XWayland do not run a second repeat
  stream, and sends repeated wl_keyboard.key presses itself.
- Route repeats of input-method-consumed keys through
  WSeatKeyboardFilter so IMEs repeat them through their own virtual
  keyboard; virtual-keyboard events are not repeated twice.
- This makes long-press BackSpace and other repeatable keys work instead
  of producing only one key press.

* Sun Dec 06 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-22.20261206git0ee66a2c
- Track treeland-enhanced master 0ee66a2c.  This includes the final
  window-centering and X11 client-position handling, the prelaunch
  splash switch defaulting to off, the fractional Gdk/UnscaledDPI fix,
  and the pointer-drag hover/release fix.
- The local logo-resource patch still applies cleanly; no patch changes
  are needed.

* Sun Dec 06 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-21.20261206git0f44f5c8e
- Track treeland-enhanced 0f44f5c8e: keep the window-centering and
  prelaunch-splash defaults, and re-apply an X11 client position after the
  compositor-side titlebar appears.  This honors Qt/VLC client-area
  coordinates instead of shifting the content down by the titlebar.
- Explicit X11 positions remain authoritative; no application is forcibly
  centered when it declared a position.

* Sun Dec 06 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-20.20261206gitce28ec82d
- Track treeland-enhanced ce28ec82d: keep the window-centering and
  parent-dialog placement changes, and default the global prelaunch
  splash switch to off so a new session does not show startup splash
  placeholders unless the user opts in through DConfig.
- Explicit DConfig values are preserved; the per-app splash switch keeps
  its existing default so enabling the global switch restores the old
  behavior.

* Sun Dec 06 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-19.20261206git27fc69e6c
- Track treeland-enhanced 27fc69e6c, which centers every automatic
  toplevel instead of cascading by appId.  GTK4 second windows,
  parentless dialogs such as the trash confirmation, and XWayland
  windows without an explicit position now center on the work area.
- Center transient dialogs on their parent output using the final
  placement size, and make the one-shot placement state per wrapper so
  restoring a window or moving it between outputs does not re-center it.
- Expect dde-wlroots 0.20.2-6 with the stock pointer-grab replacement.

* Sat Dec 05 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-18.20261205gitb1a67a6
- Track treeland-enhanced b1a67a6, which folds the pointer-drag hover fix
  into Waylib and drops the local DnD patch.
- Built against dde-wlroots 0.20.2-6 with stock pointer-grab replacement.

* Sat Dec 05 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-17.20261205gita49e9cd
- Release the implicit Qt Quick pointer grab when a native pointer drag
  starts.  A drag that begins inside a popup can have an exclusive grabber
  that does not match the last hover target; while that grab remained,
  Qt kept delivering the drag's mouse moves to the popup item instead of
  the surface under the cursor, so wlr drag focus never reached the dock
  and the dock's DropArea never received wl_data_device.enter.
- Replace the previous drag-focus and popup-grab patches.  The drag
  keyboard grab already keeps the popup alive for the duration of the
  drag, and no popup input masking or dock-wide DropArea is needed.

* Sat Dec 05 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-12.20261205gita49e9cd
- Commit the pointer-drag release fallback on top of the release-7
  baseline.  When the physical release is delivered to a compositor QML
  item that does not forward it to WSeat, the fallback ends the drag so it
  cannot leave the drag icon and data source active forever.  The fallback
  only applies to WLR_DRAG_GRAB_KEYBOARD_POINTER and keeps the normal
  release path unchanged when Qt already forwarded it.

* Sat Dec 05 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-11.20261205git07b24a1
- Revert the pointer-focus latch.  It did not fix the stuck drags and
  changed hover/focus behavior around popups and layer-shell surfaces.
- Keep only the release fallback: when a Wayland drag is still active after
  Qt delivered the physical release to a compositor item that did not
  forward it to WSeat, deliver the release to the drag grab so the drag
  always ends with a drop or a cancellation.
- Built against dde-wlroots with stock pointer-grab replacement so popup
  grabs no longer redirect drag focus away from dde-shell drop targets.

* Sat Dec 05 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-10.20261205git5cbb3c0
- End an active Wayland drag when the physical release is delivered to a
  compositor QML item (panel, dock, decoration, overlay) which does not
  forward it to WSeat.  Previously the drag grab never saw the release and
  the drag icon and wl_data_source stayed active forever, which also made
  the next drag in the same app fail to start.
- If the release reached another grab (for example a popup) but the drag
  survived it, invoke the drag grab directly once the button state is empty.

* Sat Dec 05 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-9.20261205gite949f4d
- Rebuild against dde-wlroots 0.20.2-4, which keeps the active drag's
  pointer/keyboard/touch grabs when an xdg-popup requests a grab and
  makes popup grab teardown end only the popup's own grabs.  This fixes
  Wayland-native and XWayland drags that stayed active forever after a
  popup (for example the launchpad) appeared and closed mid-drag.

* Sat Dec 05 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-8.20261205gite949f4d
- Keep the implicit pointer grab on the surface that received the
  button press. A popup or layer-shell overlay appearing under the
  cursor during a drag can no longer take the focus, which used to make
  wlroots drop the release (and XWayland stop delivering it) and left
  tab/tray drags stuck.
- Enter the surface under the cursor again after the last button is
  released, and accept wlroots' drag focus so repeated drag-and-drop
  targets settle.

* Fri Dec 04 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-7.20261204git4bbc0bb
- Commit a staged mode together with a buffer rendered at the new mode
  size instead of dropping the frame, so a mode change no longer shows
  the old framebuffer during the switch.
- Verify the kernel CRTC mode after a modeset and retry once with
  ALLOW_MODESET if the kernel did not apply it. Keep the pending
  mode/enabled state after a failed commit and retry once, with no
  polling or idle wakeups.

* Fri Dec 04 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-6.20261204gitf2e4d94
- Force a full output modeset when a new session is selected, when the
  first commit of an output helper runs, and after any failed output
  commit.  This resynchronizes the kernel CRTC with the cached output
  mode after a VT switch where dde-seatd keeps the session active.
- Keep a pending mode/enabled output state for retry instead of dropping
  it after the first failed commit.

* Fri Dec 04 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-5.20261204gite0f92e4
- Rebase onto upstream 6622ee6 and keep the Vulkan renderer,
  XWayland stacking, input-method and popup fixes on top.
- Force the first output commit after a VT switch to resynchronize the
  CRTC mode with DRM_MODE_ATOMIC_ALLOW_MODESET.  This fixes the black
  screen after login when amdgpu.runpm=0 is used.

* Fri Dec 04 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-4.20261204git5af847d
- Track the latest treeland-enhanced master for the Waylib render-buffer
  and output-render helper fixes.

* Thu Dec 03 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-3.20261203gitfb20de3
- Track the latest treeland-enhanced master for the Vulkan/GLES2/Pixman
  fallback chain, Qt Quick Vulkan integration, Xwayland stacking and
  input-method fixes.
- Build against the new dde-wlroots Vulkan render-buffer API.

* Wed Dec 02 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-2.20261202git49aaf0d
- Do not restart the running Treeland compositor on package upgrade.
  Match Debian's dh_installsystemd --no-start --no-stop-on-upgrade.

* Wed Dec 02 2026 mozixun <mozixun@fedoraproject.org> - 0.12.2-1.20261202git49aaf0d
- Track the Fedora-Remix-DDE treeland-enhanced master branch and update
  to Treeland 0.12.2.

* Mon Nov 30 2026 mozixun <mozixun@fedoraproject.org> - 0.12.1-2.20261130git5486f6b
- Track the LFRon treeland-fix fedora-mainline branch.

* Mon Nov 30 2026 mozixun <mozixun@fedoraproject.org> - 0.12.1-1.20261130git29a8353
- Update to Treeland 0.12.1 mainline and consume the split-out
  dde-wlroots static build through pkg-config.
- Build the bundled Waylib 0.6.13 without a second vendored wlroots.
- Add Qt6 Wayland client and WebSockets dependencies for the wallpaper
  factory and treeland-debug, and install the debug shell completions.

* Fri Nov 27 2026 Fedora DDE Remix contributors - 0.12.0-11
- Require the seat daemon used by the system compositor service.
- Require Xwayland, executed by the enabled treeland-xwayland helper.
- Use the correct qrc URL for the embedded greeter fallback logo.

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-10
- Avoid the gen_pnpids.sh here-document, which fails under the mock
  build shell.

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-9
- Require the hwdata package for pnp.ids.

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-8
- Add mpv-devel and pkgconfig(systemd).

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-7
- Add Qt6HttpServer for treeland-debug.

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-6
- Add Qt6GuiPrivate/Qt6CorePrivate.

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-5
- Add the Xwayland xcb module set.

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-4
- Add glslang for the Vulkan renderer.

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-3
- Add the full XCB dependency set and xwayland for the X11 backend.

* Sun Nov 22 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-2
- Require libdisplay-info-devel and hwdata-devel.

* Sat Nov 21 2026 mozixun <mozixun@fedoraproject.org> - 0.12.0-1
- Initial Fedora package.
