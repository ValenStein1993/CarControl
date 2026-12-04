#!/usr/bin/env bash
# scripts/run_sim.sh
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

cd "$ROOT/App"
colcon build --cmake-args -DCMAKE_BUILD_TYPE=Debug
source "$ROOT/App/install/setup.bash"

cd "$ROOT/Testing/gazebo_sim"
colcon build
source "$ROOT/Testing/gazebo_sim/install/setup.bash"

python3 "$ROOT/Testing/gazebo_sim/install/model/share/model/src/generate_model.py"
ros2 launch startup_sim launch_simulation.py