#!/usr/bin/env python3
"""Export a config_veh.yaml for a CARLA vehicle blueprint.

Spawns the vehicle once, reads its geometry and physics from CARLA and writes
the same structure as Testing/gazebo_sim/src/model/src/config_veh.yaml.

Conventions (same as the Gazebo model):
  - chassis frame = centre of the vehicle bounding box (centre of the entire body)
  - x forward, y left, z up (CARLA is left-handed, so y is flipped)
  - units: metres, radians

Usage:
  python3 export_config_veh.py --blueprint vehicle.tesla.model3 -o config_veh.yaml
"""
import argparse
import math
import time

import carla
import numpy as np
import yaml


def to_chassis(p_vehicle, bbox_center):
    """CARLA vehicle frame (left-handed) -> chassis frame (right-handed, origin at bbox centre)."""
    return np.array([p_vehicle[0] - bbox_center[0],
                     -(p_vehicle[1] - bbox_center[1]),
                     p_vehicle[2] - bbox_center[2]])


def r(v):
    return round(float(v), 4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--blueprint", default="vehicle.tesla.model3")
    ap.add_argument("-o", "--output", default="config_veh.yaml")
    # sensor mounting positions in the CARLA vehicle frame (as passed to carla.Location at attach time)
    ap.add_argument("--lidar-pos", type=float, nargs=3, default=[0.0, 0.0, 2.0], metavar=("X", "Y", "Z"))
    ap.add_argument("--imu-pos", type=float, nargs=3, default=[0.0, 0.0, 0.0], metavar=("X", "Y", "Z"))
    # noise: must match the noise attributes set on the CARLA sensor blueprints
    ap.add_argument("--imu-accel-stddev", type=float, default=0.02)
    ap.add_argument("--imu-yawrate-stddev", type=float, default=0.01)
    ap.add_argument("--lidar-stddev", type=float, default=0.02)
    ap.add_argument("--steering-stddev", type=float, default=0.001)
    ap.add_argument("--wheelencoder-stddev", type=float, default=0.01)
    # not available from CARLA
    ap.add_argument("--wheel-width", type=float, default=0.22)
    ap.add_argument("--map-resolution", type=float, default=0.1)
    args = ap.parse_args()

    client = carla.Client(args.host, args.port)
    client.set_timeout(30.0)
    world = client.get_world()

    bp = world.get_blueprint_library().find(args.blueprint)
    vehicle = None
    for sp in world.get_map().get_spawn_points():
        vehicle = world.try_spawn_actor(bp, sp)
        if vehicle:
            break
    if vehicle is None:
        raise RuntimeError("no free spawn point found")

    try:
        # let the physics settle so wheel positions are valid
        for _ in range(5):
            if world.get_settings().synchronous_mode:
                world.tick()
            else:
                world.wait_for_tick()
        time.sleep(0.5)

        physics = vehicle.get_physics_control()
        bbox = vehicle.bounding_box
        bbox_center = np.array([bbox.location.x, bbox.location.y, bbox.location.z])
        world_to_vehicle = np.array(vehicle.get_transform().get_inverse_matrix())

        # wheel order for 4-wheeled vehicles: FL, FR, RL, RR; positions in world coordinates [cm]
        wheels = []
        for w in physics.wheels:
            p_world = np.array([w.position.x / 100.0, w.position.y / 100.0, w.position.z / 100.0, 1.0])
            p_vehicle = (world_to_vehicle @ p_world)[:3]
            wheels.append(to_chassis(p_vehicle, bbox_center))
        if len(wheels) != 4:
            raise RuntimeError(f"expected 4 wheels, got {len(wheels)}")
        fl, fr, rl, rr = wheels

        front_x = 0.5 * (fl[0] + fr[0])
        rear_x = 0.5 * (rl[0] + rr[0])
        wheelbase = front_x - rear_x
        wheeltrack = 0.5 * (abs(fl[1] - fr[1]) + abs(rl[1] - rr[1]))
        radius = np.mean([w.radius for w in physics.wheels]) / 100.0
        max_steering = math.radians(max(physics.wheels[0].max_steer_angle,
                                        physics.wheels[1].max_steer_angle))

        lidar = to_chassis(np.array(args.lidar_pos), bbox_center)
        imu = to_chassis(np.array(args.imu_pos), bbox_center)

        config = {
            "map": {"resolution": r(args.map_resolution)},
            "sensors": {
                "imu": {
                    "pos_chassis": {"x": r(imu[0]), "y": r(imu[1]), "z": r(imu[2])},
                    "stddev": {"accel": r(args.imu_accel_stddev), "yaw_rate": r(args.imu_yawrate_stddev)},
                },
                "lidar": {
                    "pos_chassis": {"x": r(lidar[0]), "y": r(lidar[1]), "z": r(lidar[2])},
                    "stddev": r(args.lidar_stddev),
                },
                "potentiometer": {"stddev": r(args.steering_stddev)},
                "wheelencoder": {"stddev": r(args.wheelencoder_stddev)},
            },
            "vehicle": {
                "max_steering": r(max_steering),
                "wheelbase": r(wheelbase),
                "wheeltrack": r(wheeltrack),
                "chassis": {
                    "length": r(2 * bbox.extent.x),
                    "height": r(2 * bbox.extent.z),
                    "width": r(2 * bbox.extent.y),
                },
                "wheels": {"radius": r(radius), "width": r(args.wheel_width)},
            },
        }

        with open(args.output, "w") as f:
            yaml.safe_dump(config, f, sort_keys=False)
        print(f"wrote {args.output}")

        # the App assumes the axles at +-wheelbase/2 around the chassis frame
        offset = 0.5 * (front_x + rear_x)
        if abs(offset) > 0.01:
            print(f"WARNING: axles are not symmetric around the body centre "
                  f"(front {front_x:.3f} m, rear {rear_x:.3f} m, offset {offset:.3f} m)")
    finally:
        vehicle.destroy()


if __name__ == "__main__":
    main()
