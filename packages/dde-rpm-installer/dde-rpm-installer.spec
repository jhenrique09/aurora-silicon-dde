Name:           dde-rpm-installer
Version:        0.1.1
Release:        1%{?dist}
Summary:        Install local RPM packages from the Deepin desktop

# The icons and translations come from deepin-deb-installer.
License:        GPL-3.0-or-later AND LGPL-3.0-or-later
URL:            https://github.com/jhenrique09/dde-rpm-installer
Source0:        %{url}/archive/refs/tags/v%{version}/%{name}-%{version}.tar.gz

BuildRequires:  cmake
BuildRequires:  desktop-file-utils
BuildRequires:  gcc-c++
BuildRequires:  ninja-build
BuildRequires:  pkgconfig(rpm) >= 4.18
BuildRequires:  cmake(Dtk6Core)
BuildRequires:  cmake(Dtk6Gui)
BuildRequires:  cmake(Dtk6Widget)
BuildRequires:  cmake(Qt6Concurrent)
BuildRequires:  cmake(Qt6Core)
BuildRequires:  cmake(Qt6DBus)
BuildRequires:  cmake(Qt6LinguistTools)
BuildRequires:  cmake(Qt6Test)
BuildRequires:  cmake(Qt6Widgets)
# %%check only
BuildRequires:  gnupg2
BuildRequires:  python3
BuildRequires:  rpm-build
BuildRequires:  rpm-sign

# Every installation goes through this D-Bus service.
Requires:       dnf5daemon-server
Requires:       hicolor-icon-theme
# The icons of the interface are SVG files.
Requires:       qt6-qtsvg%{?_isa}

%description
Opens RPM files with a double click on the Deepin desktop: shows what a package
is and who signed it, then installs, updates or removes it, one at a time or
several together. Dependencies come from the enabled repositories, through
dnf5daemon-server, and the changes are shown before anything is done.

It warns about packages without a known signature, about packages that would
replace a build made for the Aurora Fedora Remix, and about programs that were
not built for the 16 KB memory pages of Apple Silicon.

A fork of deepin-deb-installer. Not affiliated with Deepin or Fedora.

%prep
%autosetup

%build
%cmake -G Ninja
%cmake_build

%install
%cmake_install
%find_lang %{name} --with-qt --without-mo

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{name}.desktop
# Without root and without the package service: only the reading of packages.
%ctest

%files -f %{name}.lang
%license LICENSE LICENSES/LGPL-3.0-or-later.txt
%doc README.md
%{_bindir}/%{name}
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/scalable/apps/%{name}.svg
%dir %{_datadir}/%{name}
%dir %{_datadir}/%{name}/translations
# the English plurals
%{_datadir}/%{name}/translations/%{name}.qm

%changelog
* Sun Dec 27 2026 aurora-silicon-dde maintainers - 0.1.1-1
- Internal names only: nothing in the source is called "deb" anymore

* Sun Dec 27 2026 aurora-silicon-dde maintainers - 0.1.0-1
- Initial package
