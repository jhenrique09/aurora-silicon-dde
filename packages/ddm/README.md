# ddm

Spec and patches of `ddm` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `ddm 0.5.0-20.aurora2`. Unlocks a locked Treeland session with a fingerprint or the password. Adds the `ddm-fingerprint` PAM service. The login screen keeps asking for the password only.

### Patch100: [`aurora-0001-lockscreen-unlock-a-locked-session-with-a-fingerprint.patch`](aurora-0001-lockscreen-unlock-a-locked-session-with-a-fingerprint.patch)

**lockscreen: unlock a locked session with a fingerprint**

The lock screen of Treeland sends the user and the password to ddm, which
checks them on the "ddm" PAM service. PAM runs one conversation at a time,
so a reader in that stack would make the password wait for the finger, and
Auth::authenticate() blocks the daemon until PAM answers.
