#!/usr/bin/env bash
set -e
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"

cd "$ROOT/App"
colcon build --cmake-args  --no-warn-unused-cli -DCMAKE_BUILD_TYPE=Release -DVEHICLE_CONFIG="$ROOT/Testing/gazebo_sim/src/model/src/config_veh.yaml" -DINTERFACE_CONFIG="$ROOT/Testing/gazebo_sim/src/model/src/config_interface.yaml"
source "$ROOT/App/install/setup.bash"