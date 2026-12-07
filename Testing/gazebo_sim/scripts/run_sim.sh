#!/usr/bin/env bash
# scripts/run_sim.sh
set -e
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"

source /opt/ros/jazzy/setup.bash
source "$ROOT/App/install/setup.bash"
source "$ROOT/Testing/gazebo_sim/install/setup.bash"

python3 "$ROOT/Testing/gazebo_sim/install/model/share/model/src/generate_model.py"
ros2 launch startup_sim launch_simulation.py headless:=true
