%bcond check 1

# Directory, QML module and translation prefix of the plugin.
%global plugin     auroraTrackpad
# The Control Center only loads plugins from the directory of its plugin API.
%global plugindir  %{_libdir}/dde-control-center/plugins_v1.1

Name:           aurora-dde-trackpad-dcc
Version:        0.1.0
Release:        1%{?dist}
Summary:        Force Touch click settings in the Deepin Control Center
License:        GPL-3.0-or-later
# Part of aurora-silicon-dde; the tarball is made with "make dist".
Source0:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-trackpad-dcc/%{name}-%{version}.tar.gz

BuildRequires:  cmake
BuildRequires:  ninja-build
BuildRequires:  gcc-c++
BuildRequires:  cmake(Qt6Core)
BuildRequires:  cmake(Qt6Qml)
BuildRequires:  cmake(Qt6LinguistTools)
BuildRequires:  cmake(Dtk6Core)
BuildRequires:  cmake(DdeControlCenter)
%if %{with check}
BuildRequires:  cmake(Qt6Test)
BuildRequires:  python3
%endif

# The helper, its polkit action and pkexec.
Requires:       aurora-dde-trackpad
Requires:       dde-control-center%{?_isa} >= 6.3
# Installed on its own accord where both ends are present.
Supplements:    (aurora-dde-trackpad and dde-control-center)

%description
A plugin for the Deepin Control Center that adds a "Click" section to the
Touchpad page (Bluetooth and Devices, Mouse and Touchpad) on Apple Silicon
Macs whose trackpad clicks are played by the host:

* Click Level: light, medium or firm;
* Force Click: the key a deep press sends (none, Info or F13).

It is the counterpart of the Force Touch section Aurora adds to the Touchpad
page of Plasma's System Settings. The settings are read from the helper of
aurora-dde-trackpad and changed through pkexec, under the polkit action
aurora-silicon-dde.trackpad.set-click.

On machines whose trackpad firmware plays the click itself, without a Force
Touch trackpad or without the helper, the section does not show.

%prep
%autosetup

%build
%cmake -GNinja -DBUILD_TESTING=%{?with_check:ON}%{!?with_check:OFF}
%cmake_build

%install
%cmake_install

%if %{with check}
%check
%ctest
# The plugin must run the helper and pkexec where their packages install them.
strings %{buildroot}%{plugindir}/%{plugin}/%{plugin}.so > plugin.strings
grep -qx '/usr/libexec/aurora-dde-trackpad/aurora-trackpad-click' plugin.strings
grep -qx '/usr/bin/pkexec' plugin.strings
%endif

%files
%license LICENSE
%doc README.md
%dir %{plugindir}/%{plugin}
%{plugindir}/%{plugin}/%{plugin}.so
%{plugindir}/%{plugin}/lib%{plugin}_qml.so
%{plugindir}/%{plugin}/qmldir
%{_datadir}/dde-control-center/translations/v1.1/%{plugin}_*.qm
%dir %{_datadir}/dsg/configs/org.deepin.dde.control-center/auroratrackpad
%{_datadir}/dsg/configs/org.deepin.dde.control-center/auroratrackpad/org.deepin.dde.control-center.modulepaths.json

%changelog
* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.1.0-1
- Initial package: Click Level and Force Click key in the Touchpad page of the
  Control Center, on top of the aurora-dde-trackpad helper
