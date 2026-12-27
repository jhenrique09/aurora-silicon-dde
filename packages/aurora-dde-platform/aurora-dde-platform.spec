# Where DTK looks for packaged DConfig overrides:
#   <DSG data dir>/configs/overrides/<appid>/<config name>/<subpath>/*.json
%global dsg_overrides %{_datadir}/dsg/configs/overrides
%global kb_overrides  %{dsg_overrides}/org.deepin.dde.keybinding/org.deepin.shortcut
%global kb_subpath    org.deepin.dde.keybinding.shortcut.app
%global pwr_overrides %{dsg_overrides}/org.deepin.dde.daemon/org.deepin.dde.daemon.power

Name:           aurora-dde-platform
Version:        0.1.0
Release:        4%{?dist}
Summary:        Apple Silicon integration for the Deepin desktop on Aurora

License:        MIT
# No URL yet: the public aurora-silicon-dde repository is not published.
BuildArch:      noarch

Source0:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/LICENSE
Source1:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/README.md
# ddm.service drop-ins
Source10:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/10-aurora-notch.conf
Source11:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/10-aurora-plymouth.conf
# treeland.service drop-in and its helper (vulkan subpackage)
Source20:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/20-aurora-render-node.conf
Source21:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/render-node-env
# DConfig overrides
Source30:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/dconfig-shortcut-screenshot.json
Source31:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/dconfig-shortcut-fullscreen-screenshot.json
Source32:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/dconfig-shortcut-toggle-multitaskview.json
Source33:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/dconfig-power-button.json
# Default applications
Source40:       https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-platform/dde-mimeapps.list

BuildRequires:  systemd-rpm-macros
# %%check only
BuildRequires:  python3

# The Apple hardware stack this package glues the desktop to.
Requires:       aurora-platform
# ddm.service, which the login drop-ins extend.
Requires:       ddm
# The shortcut and power DConfig descriptors that the overrides change, and
# the services that read them.
Requires:       dde-services
# The DConfig daemon that applies overrides; owns the overrides directory.
Requires:       dde-app-services
# The global themes of deepin. The DDE group installs only nirvana, and deepin
# gets the others from its app store, which Fedora does not have. Weak
# dependencies: each can be removed, and one that the Remix Copr cannot
# install at the moment is skipped. deepin-desktop-theme-vintage is left out
# because its wallpapers are not in deepin-wallpapers.
Recommends:     deepin-desktop-theme-bloom
Recommends:     deepin-desktop-theme-flow
Recommends:     deepin-desktop-theme-hazy-color
Recommends:     deepin-desktop-theme-macaron
Recommends:     deepin-desktop-theme-organic-glass
Recommends:     deepin-desktop-theme-origin
Recommends:     deepin-desktop-theme-square
# Opens RPM files; dde-mimeapps.list makes it the default for them.
Recommends:     dde-rpm-installer

%description
Glue between Aurora Fedora Remix (Apple Silicon) and the Deepin Desktop
Environment running on the Treeland compositor. Aurora ships this kind of
integration for KDE Plasma and GNOME only; this package brings the same
defaults to a system that has neither.

It contains no programs, only configuration:

* ddm.service drop-ins that hide the display notch before the login screen
  and wait for the boot splash to release the display.
* Default keyboard shortcuts: interactive screenshot on Print and on
  Shift+Super+S (what the screenshot key of recent Logitech keyboards sends),
  full-screen screenshot on Ctrl+Alt+A, and the Mission Control key (F3) on
  the multitasking view.
* Power defaults: a short press of the power button (the Touch ID sensor)
  suspends instead of opening the shutdown screen.

It also makes dde-rpm-installer the default for RPM files, and recommends it.

It also recommends the global themes of deepin, so that the Personalization
page of the Control Center has more than one to choose from.

All shortcut and power settings are defaults. Anything a user has changed in
the Control Center keeps its value.

%package vulkan
Summary:        Let Treeland use its Vulkan renderer on Apple Silicon
Requires:       treeland
Requires:       aurora-platform

%description vulkan
Apple Silicon Macs have separate DRM devices for the display controller and
the GPU. wlroots cannot pair the two for its Vulkan renderer, so Treeland
falls back to GLES2. This package adds a treeland.service drop-in that points
wlroots at the GPU render node (WLR_RENDER_DRM_DEVICE), found at each start.

It is opt-in because wlroots still calls its Vulkan renderer experimental.
Remove the package and restart to go back to GLES2.

%prep
%setup -q -c -T
cp -p %{SOURCE0} %{SOURCE1} .

%build
# Nothing to build.

%install
install -Dpm0644 %{SOURCE10} %{buildroot}%{_unitdir}/ddm.service.d/10-aurora-notch.conf
install -Dpm0644 %{SOURCE11} %{buildroot}%{_unitdir}/ddm.service.d/10-aurora-plymouth.conf

install -Dpm0644 %{SOURCE20} %{buildroot}%{_unitdir}/treeland.service.d/20-aurora-render-node.conf
install -Dpm0755 %{SOURCE21} %{buildroot}%{_libexecdir}/aurora-dde/render-node-env

install -Dpm0644 %{SOURCE30} %{buildroot}%{kb_overrides}/%{kb_subpath}.screenshot/50-aurora.json
install -Dpm0644 %{SOURCE31} %{buildroot}%{kb_overrides}/%{kb_subpath}.fullscreen-screenshot/50-aurora.json
install -Dpm0644 %{SOURCE32} %{buildroot}%{kb_overrides}/%{kb_subpath}.toggle-multitaskview/50-aurora.json
install -Dpm0644 %{SOURCE33} %{buildroot}%{pwr_overrides}/50-aurora-power-button.json

install -Dpm0644 %{SOURCE40} %{buildroot}%{_datadir}/applications/dde-mimeapps.list

%check
for f in %{SOURCE30} %{SOURCE31} %{SOURCE32} %{SOURCE33}; do
    python3 -c 'import json, sys
doc = json.load(open(sys.argv[1]))
assert doc["magic"] == "dsg.config.override", "magic"
assert doc["version"] == "1.0", "version"
# DTK refuses to load a configuration whose override has an entry without a value.
assert doc["contents"] and all("value" in item for item in doc["contents"].values()), "value"' "$f"
done
# Every line is a group, or a type with desktop files that end in ";".
test "$(grep -cvE '^(\[Default Applications\]|[a-z-]+/[a-z0-9.+-]+=([A-Za-z0-9._-]+\.desktop;)+)$' %{SOURCE40})" = 0
sh -n %{SOURCE21}
# The helper finds nothing in an empty tree, writes no file and still succeeds.
AURORA_DDE_SYSFS=%{_builddir}/no-sysfs sh %{SOURCE21} %{_builddir}/render-node.env
test ! -e %{_builddir}/render-node.env

# treeland's udev rule gives the video group write access to the backlight,
# but only matches ACTION=="add": installed on a running system, the panel
# brightness stays read-only for the compositor until the next boot. Replay
# the event when that is the case. Does nothing at boot time, in image builds,
# or once the permission is right.
%triggerin -- treeland
if [ -S /run/udev/control ] && command -v udevadm >/dev/null 2>&1; then
    for f in /sys/class/backlight/*/brightness; do
        [ -e "$f" ] || continue
        if [ "$(stat -c %%G "$f" 2>/dev/null)" != video ]; then
            udevadm trigger --action=add --subsystem-match=backlight || :
            break
        fi
    done
fi

%files
%license LICENSE
%doc README.md
%dir %{_unitdir}/ddm.service.d
%{_unitdir}/ddm.service.d/10-aurora-notch.conf
%{_unitdir}/ddm.service.d/10-aurora-plymouth.conf
%dir %{dsg_overrides}/org.deepin.dde.keybinding
%dir %{kb_overrides}
%dir %{kb_overrides}/%{kb_subpath}.screenshot
%dir %{kb_overrides}/%{kb_subpath}.fullscreen-screenshot
%dir %{kb_overrides}/%{kb_subpath}.toggle-multitaskview
%{kb_overrides}/%{kb_subpath}.screenshot/50-aurora.json
%{kb_overrides}/%{kb_subpath}.fullscreen-screenshot/50-aurora.json
%{kb_overrides}/%{kb_subpath}.toggle-multitaskview/50-aurora.json
%dir %{dsg_overrides}/org.deepin.dde.daemon
%dir %{pwr_overrides}
%{pwr_overrides}/50-aurora-power-button.json
%{_datadir}/applications/dde-mimeapps.list

%files vulkan
%license LICENSE
%dir %{_unitdir}/treeland.service.d
%{_unitdir}/treeland.service.d/20-aurora-render-node.conf
%dir %{_libexecdir}/aurora-dde
%{_libexecdir}/aurora-dde/render-node-env

%changelog
* Sun Dec 27 2026 aurora-silicon-dde maintainers - 0.1.0-4
- Do not name Discover as the second choice for RPM files

* Sun Dec 27 2026 aurora-silicon-dde maintainers - 0.1.0-3
- Open RPM files with dde-rpm-installer, and recommend it

* Sun Dec 27 2026 aurora-silicon-dde maintainers - 0.1.0-2
- Recommend the global themes of deepin, which has them in its app store

* Fri Dec 25 2026 aurora-silicon-dde maintainers - 0.1.0-1
- Initial package: notch and boot splash drop-ins for DDM, default shortcuts
  (screenshot, Mission Control), power button suspends
- vulkan subpackage: render node drop-in for Treeland
