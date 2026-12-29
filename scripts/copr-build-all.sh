#!/bin/bash
# Creates our Copr project, if it does not exist yet, and submits a build of
# the packages of https://github.com/jhenrique09/aurora-silicon-dde. The Copr
# downloads each spec, and the files it names, from the main branch.
#
#   copr-build-all.sh [project [package...]]
#
# Without packages, all of them are submitted in dependency order: treeland
# waits for ddm and dde-wlroots, aurora-dde-trackpad-dcc for
# dde-control-center. With packages, only those are submitted, together.
#
# Needs the API token of the Fedora account in ~/.config/copr: log in at
# https://copr.fedorainfracloud.org/api/ and save what that page shows.
# copr-cli runs in a container, so nothing is installed on the host.
set -euo pipefail

PROJECT=${1:-aurora-silicon-dde}
[ $# -gt 0 ] && shift
CONF=${COPR_CONFIG:-$HOME/.config/copr}

if [ ! -f "$CONF" ]; then
    echo "No Copr token in $CONF." >&2
    echo "Log in at https://copr.fedorainfracloud.org/api/ and save the file it shows there." >&2
    exit 1
fi

podman run --rm -i --security-opt label=disable \
    -v "$CONF":/root/.config/copr:ro \
    registry.fedoraproject.org/fedora:45 bash -s -- "$PROJECT" "$@" <<'INSIDE'
set -euo pipefail
project=$1
shift
raw=https://raw.githubusercontent.com/jhenrique09/aurora-silicon-dde/refs/heads/main/packages
chroot=fedora-45-aarch64

dnf -y -q install copr-cli >/dev/null
owner=$(copr-cli whoami)
copr=$owner/$project

if ! copr-cli get "$copr" >/dev/null 2>&1; then
    echo "Creating $copr"
    # The build dependencies of DDE come from the Remix Copr. A priority
    # under the default of 99 makes dnf keep our build of a package when the
    # Remix publishes a newer one that does not have our patches yet.
    copr-cli create "$copr" --chroot "$chroot" \
        --repo copr://mozixun/Fedora-DDE-Remix \
        --enable-net on --repo-priority 50 \
        --description "DDE packages of the Fedora Remix DDE with the fixes made for Apple Silicon (Aurora Fedora Remix), plus the packages that glue the two together. Built from https://github.com/jhenrique09/aurora-silicon-dde" \
        --instructions "Enable the Aurora repository and mozixun/Fedora-DDE-Remix first, then this project. See https://github.com/jhenrique09/aurora-silicon-dde"
fi

# submit <package> [build options]: prints the id of the new build
submit() {
    local package=$1 id
    shift
    id=$(copr-cli build --nowait "$@" "$copr" "$raw/$package/$package.spec" |
        sed -n 's/^Created builds: //p')
    [ -n "$id" ] || { echo "no build id for $package" >&2; exit 1; }
    echo "$package: build $id" >&2
    echo "$id"
}

if [ $# -gt 0 ]; then
    first=$(submit "$1")
    shift
    for package in "$@"; do
        submit "$package" --with-build-id "$first" >/dev/null
    done
else
    first=$(submit ddm)
    for package in dde-wlroots dde-control-center dde-daemon dde-polkit-agent dde-shell dde-tray-loader \
        dde-services deepin-screen-recorder deepin-system-monitor \
        deepin-terminal dde-account-faces dde-fprintd-bridge dde-rpm-installer \
        aurora-dde-whitepoint aurora-dde-platform aurora-dde-trackpad \
        aurora-camera-denoise; do
        submit "$package" --with-build-id "$first" >/dev/null
    done
    second=$(submit treeland --after-build-id "$first")
    submit aurora-dde-trackpad-dcc --with-build-id "$second" >/dev/null
fi

echo "https://copr.fedorainfracloud.org/coprs/$copr/builds/"
INSIDE
