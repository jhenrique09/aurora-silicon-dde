# dde-control-center

Spec and patches of `dde-control-center` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `dde-control-center 6.3.2-2.aurora12`. Display page: the Main Screen selector, the Identify labels and readable monitor names. Accounts page: fingerprint enrollment in a Treeland session. About page: the name, edition, logo and site that a remix of Fedora has in `os-release`, and Treeland as the graphics platform. Personalization page: no "More Wallpapers" button where the app store it opens is missing.

The fingerprint page talks to [`dde-fprintd-bridge`](../dde-fprintd-bridge/README.md); without it the page stays hidden.

`aurora-0001` and `aurora-0002` are proposed upstream as [linuxdeepin/dde-control-center#3802](https://github.com/linuxdeepin/dde-control-center/pull/3802), `aurora-0003` as [#3803](https://github.com/linuxdeepin/dde-control-center/pull/3803) and `aurora-0013` as [#3805](https://github.com/linuxdeepin/dde-control-center/pull/3805).

### Patch100: [`aurora-0001-display-set-primary-screen-from-model.patch`](aurora-0001-display-set-primary-screen-from-model.patch)

**display: take the primary screen from the model, not currentValue**

The "Main Screen" combo box sets textRole but no valueRole, and its
onActivated handler assigned ComboBox.currentValue to
dccData.primaryScreen. With Qt 6.12 currentValue is undefined for this
model, so every selection failed with

### Patch101: [`aurora-0002-display-match-qt-screen-by-name.patch`](aurora-0002-display-match-qt-screen-by-name.patch)

**display: match the Qt screen by connector name first**

getQtScreen() maps a display-module screen to a QScreen by comparing
position and "logical size * devicePixelRatio" against the mode size.
On Wayland QScreen::devicePixelRatio is the integer wl_output scale, so
an output with a fractional scale never matches: a 2560x1440 monitor at
150% is 1706x960 with devicePixelRatio 2, i.e. 3412x1920.

### Patch102: [`aurora-0003-display-show-readable-monitor-names.patch`](aurora-0003-display-show-readable-monitor-names.patch)

**display: show a readable name for each monitor**

The display page shows the connector name of a monitor, such as "eDP-1"
or "DP-1", everywhere: on the tabs, in the arrangement view, in the
mode and main screen selectors, on the brightness sliders and in the
identify overlay.

### Patch103: [`aurora-0004-authentication-show-fingerprint-page-on-treeland.patch`](aurora-0004-authentication-show-fingerprint-page-on-treeland.patch)

**authentication: show the fingerprint page in the Treeland session**

The "Biometric Authentication" page of the accounts module is hidden
whenever the Control Center runs in a Treeland session.  That comes from
commit 39907278c ("chore: hide some module on treeland"), which hid it
together with the "Quick login" switch and gives no reason.  The likely
one is that the Treeland greeter and lock screen do not take biometrics.

### Patch104: [`aurora-0005-authentication-keep-enrolling-after-late-focus-change.patch`](aurora-0005-authentication-keep-enrolling-after-late-focus-change.patch)

**authentication: keep enrolling a fingerprint after a late focus change**

The fingerprint dialog cancels the enrollment when it stops being the
active window while the scan page is shown.  It also hides itself when
"Next" is clicked and shows itself again, on the scan page, once the
enrollment has started.

### Patch105: [`aurora-0006-authentication-let-the-user-choose-the-finger-to-enroll.patch`](aurora-0006-authentication-let-the-user-choose-the-finger-to-enroll.patch)

**authentication: let the user choose the finger to enroll**

The fingerprint dialog never asks which finger is being enrolled: it only
passes a free name such as "Fingerprint1" to Enroll().  That is all
deepin-authenticate needs, but a service on top of fprintd has to store
the print under one of ten fixed fingers and can only guess.  The guess
is visible later, because pam_fprintd builds its prompt from it: sudo and
polkit ask for the right index finger whichever finger was enrolled.

### Patch106: [`aurora-0007-authentication-drop-the-disclaimer-from-the-fingerprint-dialog.patch`](aurora-0007-authentication-drop-the-disclaimer-from-the-fingerprint-dialog.patch)

**authentication: drop the disclaimer from the fingerprint dialog**

Enrolling a fingerprint requires agreeing to a disclaimer in which
UnionTech presents biometric authentication as a function it provides in
UOS and refers to the UOS support for questions.  None of that applies
here: the fingerprints are handled by fprintd and pam_fprintd of the
distribution.

### Patch107: [`aurora-0008-authentication-show-the-finger-of-each-fingerprint.patch`](aurora-0008-authentication-show-the-finger-of-each-fingerprint.patch)

**authentication: show the finger of each fingerprint**

The list of fingerprints only has names such as "Fingerprint1", which do
not say which finger to use, or which one to delete.

### Patch108: [`aurora-0009-authentication-accept-the-default-names-when-renaming.patch`](aurora-0009-authentication-accept-the-default-names-when-renaming.patch)

**authentication: accept the default names when renaming**

The name field only takes ASCII letters, digits, Chinese characters and
underscores, up to 15 of them.  Many of the translated default names break
that rule: "Impressão digital 1" has spaces, an accent and 19 characters.
Clicking the pencil and leaving the field without a change turned it red
for three seconds, and no name with an accent, or in Cyrillic, Greek or
Arabic, could be typed at all.

### Patch109: [`aurora-0010-authentication-respect-how-many-fingerprints-fit.patch`](aurora-0010-authentication-respect-how-many-fingerprints-fit.patch)

**authentication: respect how many fingerprints fit**

The list always offers ten fingerprints, one per finger, but some readers
hold fewer: Touch ID takes three.  The next one was offered, went through
authorization and ended in a generic "Scan failed".

### Patch110: [`aurora-0011-systeminfo-show-the-name-logo-and-site-of-a-fedora-remix.patch`](aurora-0011-systeminfo-show-the-name-logo-and-site-of-a-fedora-remix.patch)

**systeminfo: show the name, logo and site of a Fedora remix**

On Fedora the "About This PC" page shows fixed strings and a fixed logo:
"Fedora", "Fedora Remix DDE" and the Fedora Remix logo.  A remix that
carries this desktop has a name, an edition, a logo and a site of its
own in os-release(5), and none of them reaches the page.  The About
page of KDE shows all four from there.

### Patch111: [`aurora-0012-systeminfo-name-treeland-as-the-graphics-platform.patch`](aurora-0012-systeminfo-name-treeland-as-the-graphics-platform.patch)

**systeminfo: name Treeland as the graphics platform**

The "Graphics Platform" row of the "About This PC" page says "Wayland"
in a Treeland session.  That is the protocol, and several translations
label the row as the display server, which on Wayland is the compositor.

### Patch112: [`aurora-0013-personalization-hide-more-wallpapers-without-the-app-store.patch`](aurora-0013-personalization-hide-more-wallpapers-without-the-app-store.patch)

**personalization: hide "More Wallpapers" without the app store**

The "More Wallpapers" button of the theme list asks the app store of
deepin, over D-Bus, to search for themes.  Nothing owns
com.home.appstore.client on a distribution without that store, the error
of the call is not looked at, and the button does nothing.
