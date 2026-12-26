# dde-polkit-agent

Spec and patches of `dde-polkit-agent` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `dde-polkit-agent 6.0.25-3.aurora1`. Shows the messages of the fingerprint reader in the authentication dialog, whole and translated.

### Patch100: [`aurora-0001-show-pam-messages-in-a-label-and-translate-them.patch`](aurora-0001-show-pam-messages-in-a-label-and-translate-them.patch)

**dialog: show the PAM messages in a label and translate them**

A PAM module that does not ask for a password talks to the user through
informational and error messages.  pam_fprintd is the common case: it
sends "Place your right index finger on the fingerprint reader" and
then waits for the reader, and sends "Failed to match fingerprint" when
the finger is rejected.
