#!/usr/bin/env bash

set -euo pipefail

TOOLS=(
    https://github.com/emersonmx/pen-scroll
    https://github.com/emersonmx/skelly
    https://github.com/emersonmx/tp
)

for tool in "${TOOLS[@]}"; do
    cargo install --locked --root "$HOME/.local" --git "$tool"
done

completions_path="$HOME/.cache/zsh/completions"

tp completions zsh >"$completions_path/_tp"
