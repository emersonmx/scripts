#!/bin/bash
# shellcheck disable=SC2206

if [[ "$1" != "--clean-env" ]]; then
    exec env -i HOME="$HOME" PATH="/usr/local/bin:/usr/bin:/bin" \
        /bin/bash "$0" --clean-env "$@"
fi
shift

yay -Syu

sudo -k
