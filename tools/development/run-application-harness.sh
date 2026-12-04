#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
exec python3 tools/syncscan.py simulator --open
