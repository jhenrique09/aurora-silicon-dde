%bcond check 1

Name:           aurora-dde-whitepoint
Version:        0.2.0
Release:        1%{?dist}
Summary:        Screen white point that follows the ambient light, for Treeland
# The service and the ambient white point policy (taken from the Aurora
# Silicon patch for KWin) are GPL-2.0-or-later; the Wayland protocol
# description is MIT.
License:        GPL-2.0-or-later AND MIT
# Part of aurora-silicon-dde; the tarball is made with "make dist".
Source0:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-whitepoint/%{name}-%{version}.tar.gz

BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  pkgconfig(libsystemd)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-scanner)
BuildRequires:  systemd-rpm-macros
%if %{with check}
BuildRequires:  dbus-daemon
BuildRequires:  pkgconfig(wayland-server)
BuildRequires:  python3-dbus
BuildRequires:  python3-dbusmock
%endif

# The colour of the ambient light comes from the ColorTemperature property
# that Aurora's iio-sensor-proxy adds to net.hadess.SensorProxy.
Requires:       iio-sensor-proxy
%{?systemd_requires}

%description
On machines whose ambient light sensor reports the colour of the light, the
white point of the screens follows it: warmer under warm room light, neutral
in daylight and in the dark.

aurora-dde-whitepoint is a user service for the Treeland compositor of the
Deepin desktop. It reads the sensor through iio-sensor-proxy, runs the same
ambient white point policy as KWin on Aurora Silicon, and hands the result to
Treeland as a transient white point. Treeland shows the warmer of the white
point and the night light, so the two never fight, and nothing is written to
the display settings.

It needs a Treeland that offers treeland_output_white_point_manager_v1;
without it the service stays idle and does not touch the sensor.

It is off by default: "aurora-dde-whitepoint enable" turns it on for the
user who runs it.

%prep
%autosetup

%build
%set_build_flags
%make_build BINDIR=%{_bindir}

%install
%make_install BINDIR=%{_bindir} USERUNITDIR=%{_userunitdir} USERPRESETDIR=%{_userpresetdir}

%if %{with check}
%check
%set_build_flags
%make_build -j1 check
%endif

%post
%systemd_user_post %{name}.service

%preun
%systemd_user_preun %{name}.service

%postun
%systemd_user_postun_with_restart %{name}.service

%files
%license LICENSE LICENSE.MIT
%doc README.md
%{_bindir}/%{name}
%{_userunitdir}/%{name}.service
%{_userpresetdir}/80-%{name}.preset

%changelog
* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.2.0-1
- The ambient white point is off until "aurora-dde-whitepoint enable": the
  desktop has no switch for it. A setting that was written stays as it is.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.1.0-1
- Initial package.
