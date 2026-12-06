#!/usr/bin/env bash
set -e
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"

source "$ROOT/App/install/setup.bash"

cd "$ROOT/Testing/gazebo_sim"
colcon build
source "$ROOT/Testing/gazebo_sim/install/setup.bash"
