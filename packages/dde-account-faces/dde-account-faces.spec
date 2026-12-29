Name:           dde-account-faces
Version:        1.0.19
Release:        1%{?dist}.aurora1
Summary:        Default account avatar images for DDE
License:        GPL-3.0-or-later
URL:            https://github.com/linuxdeepin/dde-account-faces
Source0:        %{url}/archive/%{version}/dde-account-faces-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  make

Requires:       accountsservice

%description
dde-account-faces provides the default user avatar images used by
AccountsService and the DDE account settings.

%prep
%autosetup -n dde-account-faces-%{version} -p1

%build
%make_build

%install
%make_install PREFIX=%{_var}
# aurora-silicon-dde: dde-daemon gives this path to every user that has not
# chosen an avatar. The Debian package creates it with update-alternatives in
# its postinst; without it the login and lock screens show an empty frame.
ln -s animal/raccoon.png %{buildroot}%{_var}/lib/AccountsService/icons/default

%check
test -f %{buildroot}%{_var}/lib/AccountsService/icons/default

%files
%license LICENSE
%doc README.md
%{_var}/lib/AccountsService/icons/*

%changelog
* Tue Dec 29 2026 aurora-silicon-dde <noreply@invalid> - 1.0.19-1.aurora1
- Add the default avatar, icons/default, which dde-daemon gives to users that
  have not chosen one. It is the same image as in the Debian package.

* Sat Nov 21 2026 mozixun <mozixun@fedoraproject.org> - 1.0.19-1
- Initial Fedora package.
