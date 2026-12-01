#!/usr/bin/env bash
set -euo pipefail
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
curl --fail --location --proto '=https' --tlsv1.2 --output "$temp/duckdb.zip" https://github.com/duckdb/duckdb/releases/download/v1.5.5/duckdb_cli-linux-amd64.zip
echo "08c0ca117111fcede14239d0093792352befdc174218c344d232c13279643d05  $temp/duckdb.zip" | sha256sum -c
mkdir -p "$HOME/.local/bin"
unzip -o "$temp/duckdb.zip" -d "$HOME/.local/bin"
curl --fail --location --proto '=https' --tlsv1.2 --output "$temp/elan.tar.gz" https://github.com/leanprover/elan/releases/download/v4.2.3/elan-x86_64-unknown-linux-gnu.tar.gz
echo "df0b2b3a439961ffcbb3985214365ffe40f49bc871df04dff268c7d8e21ca8b2  $temp/elan.tar.gz" | sha256sum -c
tar -xzf "$temp/elan.tar.gz" -C "$temp"
"$temp/elan-init" -y --no-modify-path --default-toolchain none
"$HOME/.elan/bin/elan" toolchain install "$(cat qa/lean-toolchain)"
echo "$HOME/.local/bin" >> "${GITHUB_PATH:?}"
