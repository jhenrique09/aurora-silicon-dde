%bcond check 1

Name:           dde-fprintd-bridge
Version:        0.4.0
Release:        1%{?dist}
Summary:        Fingerprint enrollment for the Deepin Control Center on top of fprintd
License:        GPL-3.0-or-later
# Part of aurora-silicon-dde; the tarball is made with "make dist".
Source0:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/dde-fprintd-bridge/%{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  make
BuildRequires:  systemd-rpm-macros
%if %{with check}
BuildRequires:  dbus-daemon
BuildRequires:  python3-dbusmock
BuildRequires:  python3-gobject-base
BuildRequires:  util-linux
%endif

Requires:       dbus-common
Requires:       fprintd
Requires:       polkit
Requires:       python3-gobject-base
%{?systemd_requires}

# Both would own org.deepin.dde.Authenticate1 on the system bus.
Conflicts:      deepin-authenticate

%description
The Deepin Control Center manages fingerprints through the D-Bus API of
deepin-authenticate (org.deepin.dde.Authenticate1), a proprietary service
that is not available on Fedora.

dde-fprintd-bridge implements the part of that API the Control Center uses
to list, enroll, rename and delete fingerprints, and forwards it to fprintd.
Face and iris are reported as unavailable.  The bridge does not authenticate
anyone: fingerprint authentication stays with pam_fprintd.

The service is started on demand by D-Bus activation and exits when idle.

%prep
%autosetup

%build
%make_build LIBEXECDIR=%{_libexecdir}

%install
%make_install LIBEXECDIR=%{_libexecdir} DATADIR=%{_datadir} UNITDIR=%{_unitdir}

%if %{with check}
%check
%make_build check
%endif

%post
%systemd_post %{name}.service

%preun
%systemd_preun %{name}.service

%postun
%systemd_postun_with_restart %{name}.service

%files
%license LICENSE
%doc README.md
%{_libexecdir}/%{name}
%{_unitdir}/%{name}.service
%{_datadir}/dbus-1/system-services/org.deepin.dde.Authenticate1.service
%{_datadir}/dbus-1/system.d/org.deepin.dde.Authenticate1.conf

%changelog
* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.4.0-1
- New method GetMaxFingers: how many fingerprints fit in the reader.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.3.0-1
- New method ListEnrolledFingers: which finger each name belongs to.

* Sat Dec 26 2026 aurora-silicon-dde <noreply@invalid> - 0.2.0-1
- Let the client choose the finger to enroll: new methods ListFreeFingers
  and EnrollFinger.  Enroll still takes the first free finger.

* Fri Dec 25 2026 aurora-silicon-dde <noreply@invalid> - 0.1.0-1
- Initial package.
