#!/usr/bin/env bash
# Same as Scripts/run_sim.sh + Scripts/run_app.sh, without building (the image is already built)
# and with the simulation running headless.
set -e
ROOT=/carcontrol

source /opt/ros/jazzy/setup.bash
source "$ROOT/App/install/setup.bash"
source "$ROOT/Testing/gazebo_sim/install/setup.bash"

# run_sim.sh
cd "$ROOT/Testing/gazebo_sim/scripts"
./run_sim.sh
