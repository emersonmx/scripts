#!/bin/bash
# shellcheck disable=SC2206

unset GOROOT GOPATH GOBIN; \
    path=(${path:#$ASDF_DATA_DIR/*}); \
    yay -Syu

sudo -k
