# aurora-platform commit the helper is taken from, unmodified.
%global platform_commit 81396244021cd57abd1f8effec8a0a2091d23f22
%global helper_sha256   c355c8d061eb2ee336aeb3e0810be1fa0812c03db2d179859e2f0d18e2668f51
%global helperdir       %{_libexecdir}/aurora-dde-trackpad

Name:           aurora-dde-trackpad
Version:        0.1.0
Release:        1%{?dist}
Summary:        Click settings for the built-in Force Touch trackpad of Apple Silicon Macs

License:        GPL-2.0-only
# No URL yet: the public aurora-silicon-dde repository is not published.
BuildArch:      noarch

# The privileged helper, as published by Aurora (GPL-2.0-only).
Source0:        https://raw.githubusercontent.com/aurora-silicon/aurora-platform/%{platform_commit}/trackpad/aurora-trackpad-click
Source1:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-trackpad/aurora-dde-trackpad
Source2:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-trackpad/aurora-silicon-dde.trackpad.policy
Source3:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-trackpad/67-aurora-dde-trackpad.rules
Source4:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-trackpad/aurora-dde-trackpad-restore.service
Source5:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-trackpad/test_cli.py
Source6:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-trackpad/LICENSE
Source7:        https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages/aurora-dde-trackpad/README.md

BuildRequires:  systemd-rpm-macros
# %%check only
BuildRequires:  python3
BuildRequires:  libxml2
BuildRequires:  polkit

Requires:       python3
Requires:       /usr/bin/pkexec
# Host-driven clicks (64-aurora-trackpad-clicks.rules) and the kernel whose
# hid-magicmouse driver has the haptic parameters.
Requires:       aurora-platform

%description
Aurora's helper for the built-in trackpad of Apple Silicon Macs whose clicks
are played by the host: how firm a click is (light, medium, firm) and which
key a Force Click (deep press) sends (none, Info or F13). The settings are
kernel module parameters, so they apply to every user and every desktop.

Aurora ships this helper only inside its GNOME Settings and Plasma packages.
This package carries the same helper on its own, for systems that have
neither, with:

* aurora-dde-trackpad, a command line front end;
* a polkit action that lets an active local user change the settings;
* a boot unit and a udev rule that replay the saved click level.

Everything is installed under names of its own, so it can be installed next
to Aurora's GNOME and Plasma copies. All of them share the saved settings in
/var/lib/aurora-trackpad and /etc/modprobe.d/90-aurora-trackpad.conf.

On Macs whose trackpad firmware plays the click itself the helper reports
"Firmware controls clicks" and changes nothing.

%prep
%setup -q -c -T
cp -p %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} %{SOURCE6} %{SOURCE7} .
# The helper must be Aurora's file, byte for byte.
echo "%{helper_sha256}  aurora-trackpad-click" | sha256sum -c -

%build
# Nothing to build.

%install
install -Dpm0755 aurora-trackpad-click %{buildroot}%{helperdir}/aurora-trackpad-click
install -Dpm0755 aurora-dde-trackpad %{buildroot}%{_bindir}/aurora-dde-trackpad
install -Dpm0644 aurora-silicon-dde.trackpad.policy \
    %{buildroot}%{_datadir}/polkit-1/actions/aurora-silicon-dde.trackpad.policy
install -Dpm0644 67-aurora-dde-trackpad.rules %{buildroot}%{_udevrulesdir}/67-aurora-dde-trackpad.rules
install -Dpm0644 aurora-dde-trackpad-restore.service \
    %{buildroot}%{_unitdir}/aurora-dde-trackpad-restore.service
# Enabled the way Aurora enables its own copies: a static symlink.
install -dm0755 %{buildroot}%{_unitdir}/multi-user.target.wants
ln -s ../aurora-dde-trackpad-restore.service %{buildroot}%{_unitdir}/multi-user.target.wants/
install -dm0755 %{buildroot}%{_localstatedir}/lib/aurora-trackpad

%check
python3 -B -m unittest -v test_cli
xmllint --noout --nonet --dtdvalid %{_datadir}/polkit-1/policyconfig-1.dtd aurora-silicon-dde.trackpad.policy
# Every file must name the helper where it is installed.
grep -q '>%{helperdir}/aurora-trackpad-click</annotate>' aurora-silicon-dde.trackpad.policy
grep -q 'RUN+="%{helperdir}/aurora-trackpad-click --restore"' 67-aurora-dde-trackpad.rules
grep -q '^ExecStart=%{helperdir}/aurora-trackpad-click --restore$' aurora-dde-trackpad-restore.service
grep -q "^HELPER = '%{helperdir}/aurora-trackpad-click'$" aurora-dde-trackpad

%files
%license LICENSE
%doc README.md
%{_bindir}/aurora-dde-trackpad
%dir %{helperdir}
%{helperdir}/aurora-trackpad-click
%{_datadir}/polkit-1/actions/aurora-silicon-dde.trackpad.policy
%{_udevrulesdir}/67-aurora-dde-trackpad.rules
%{_unitdir}/aurora-dde-trackpad-restore.service
%{_unitdir}/multi-user.target.wants/aurora-dde-trackpad-restore.service
# Shared with Aurora's GNOME Settings and Plasma packages. The helper refuses
# a state directory that is not root's or that others can write to.
%dir %attr(0755,root,root) %{_localstatedir}/lib/aurora-trackpad

%changelog
* Fri Dec 25 2026 aurora-silicon-dde maintainers - 0.1.0-1
- Initial package: Aurora's trackpad click helper with its own polkit action,
  restore unit, udev rule and a command line front end
