# aurora-camera-denoise

Spec and patches of `aurora-camera-denoise` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `aurora-camera-denoise 0.1.0-19.aurora1`. The camera filter of the Aurora Fedora Remix, rebuilt from Aurora's spec ([aurora-silicon/fedora-aurora](https://github.com/aurora-silicon/fedora-aurora), `packages/aurora-camera-denoise`, release 19) with fixes for browsers on WirePlumber 0.5.19, the version Fedora 45 ships: Firefox crashed when it opened the camera, and listed the capture stream of the filter as a second camera.

This package replaces one of the Aurora repository. Drop it when Aurora ships a release with both changes, and rebuild it on top of any newer Aurora release that does not have them yet.

`aurora-0001` and `aurora-0002` are proposed upstream as [aurora-silicon/camera-denoise#52](https://github.com/aurora-silicon/camera-denoise/pull/52), `aurora-0003` as [#54](https://github.com/aurora-silicon/camera-denoise/pull/54).

### Patch100: [`aurora-0001-wireplumber-deny-hidden-raw-cameras-before-portal-pm.patch`](aurora-0001-wireplumber-deny-hidden-raw-cameras-before-portal-pm.patch)

**wireplumber: deny hidden raw cameras before portal_pm on WirePlumber < 0.5.20**

Perm.INVALID was added to the Lua Perm table in WirePlumber 0.5.20, not
0.5.16: 0.5.14 to 0.5.19 all lack it. On those releases portal_pm falls
back to Perm.ALL as its default, so the permission manager sends
{ PW_ID_ANY, all } ahead of the per-object entries.
pw_impl_client_update_permissions() applies the array in order: a
Camera portal client is told about the hidden raw node and, in the same
batch, that it is gone. libwebrtc then frees a node that never got its
info event, and Firefox and Electron crash in pw_node_info_free(NULL),
as before the Perm.INVALID change. Fedora 45 ships WirePlumber 0.5.19.

### Patch101: [`aurora-0002-wireplumber-keep-raw-camera-under-config-default-permissions.patch`](aurora-0002-wireplumber-keep-raw-camera-under-config-default-permissions.patch)

**wireplumber: do not deny the raw camera when a config rule sets default permissions**

A rule in access.rules can give portal clients their own
default_permissions. apply-access then applies those and does not
attach the permission manager chosen in select-access, so portal_pm
never manages the client. The denial written before the attach would
stay on the client after the filter has stopped, and the application
would have no camera until it connects again.

### Patch102: [`aurora-0003-main-do-not-give-the-input-stream-a-node-description.patch`](aurora-0003-main-do-not-give-the-input-stream-a-node-description.patch)

**main: do not give the input stream a node.description**

The filter's capture stream had media.role = Camera and a
node.description ("Camera denoise input"). libwebrtc takes every node
with those two properties for a camera, whatever its media.class, so
Firefox lists the stream as a second camera for as long as the filter
is streaming, and lets the user pick it.
