#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
ctest --test-dir build --output-on-failure
sh -n discovery/SyncMyMod/autoinstall.sh
sh -n discovery/manager/SyncMyMod/autoinstall.sh
sh -n discovery/manager/SyncMyMod/finish.sh
sh -n discovery/manager/collector.template.sh
sh -n discovery/manager/storage-preflight.sh
sh -n discovery/manager/prerequisites.sh
sh -n discovery/manager/entry-test.sh
python3 -m unittest discover -s tests -v
node --check simulator/web/app.js
python3 tools/feature_inventory.py --check
python3 tools/syncscan.py package
python3 tools/syncscan.py emulation

python3 tools/resource_budget.py
