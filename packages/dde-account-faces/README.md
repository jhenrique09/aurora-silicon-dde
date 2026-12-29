# dde-account-faces

Spec and patches of `dde-account-faces` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

The spec of the Remix with one change: the package has `/var/lib/AccountsService/icons/default`, a link to the avatar that `dde-daemon` gives to users that have not chosen one. The Debian package creates it in its `postinst`. Without it the login and lock screens show an empty frame. Not sent to the Remix yet.
