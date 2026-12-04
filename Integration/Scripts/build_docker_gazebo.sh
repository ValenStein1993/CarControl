#!/usr/bin/env bash

set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

cd "$ROOT"
docker build -f Integration/Docker/Dockerfile -t carcontrol-gazebo --target gazebo .