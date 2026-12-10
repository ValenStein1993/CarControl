#!/usr/bin/env python3
"""Export the vehicle section of config_veh.yaml for a CARLA vehicle blueprint.

Spawns the vehicle once, reads its geometry from CARLA and writes it to OUTPUT.
Map, sensor and wheel width entries are not available from CARLA and have to be added manually.

Conventions (same as the Gazebo model):
  - chassis frame = centre of the vehicle bounding box (centre of the entire body)
  - x forward, y left, z up (CARLA is left-handed, so y is flipped)
  - units: metres, radians
"""
import math
import time

import carla
import numpy as np
import yaml

HOST = "localhost"
PORT = 2000
BLUEPRINT = "vehicle.tesla.model3"
OUTPUT = "config_veh.yaml"


def r(v):
    return round(float(v), 4)


def main():
    client = carla.Client(HOST, PORT)
    client.set_timeout(30.0)
    world = client.get_world()

    bp = world.get_blueprint_library().find(BLUEPRINT)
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
        world_to_vehicle = np.array(vehicle.get_transform().get_inverse_matrix())

        # wheel order for 4-wheeled vehicles: FL, FR, RL, RR; positions in world coordinates [cm]
        wheels = []
        for w in physics.wheels:
            p_world = np.array([w.position.x / 100.0, w.position.y / 100.0, w.position.z / 100.0, 1.0])
            p = (world_to_vehicle @ p_world)[:3]
            # vehicle frame -> chassis frame (origin at bbox centre, y flipped)
            wheels.append((p[0] - bbox.location.x, -(p[1] - bbox.location.y)))
        if len(wheels) != 4:
            raise RuntimeError(f"expected 4 wheels, got {len(wheels)}")
        fl, fr, rl, rr = wheels

        config = {
            "vehicle": {
                "max_steering": r(math.radians(max(physics.wheels[0].max_steer_angle,
                                                   physics.wheels[1].max_steer_angle))),
                "wheeltrack": r(0.5 * (abs(fl[1] - fr[1]) + abs(rl[1] - rr[1]))),
                "chassis": {
                    "length": r(2 * bbox.extent.x),
                    "height": r(2 * bbox.extent.z),
                    "width": r(2 * bbox.extent.y),
                    "front_axle": r(0.5 * (fl[0] + fr[0])),
                    "rear_axle": r(0.5 * (rl[0] + rr[0])),
                },
                "wheels": {"radius": r(np.mean([w.radius for w in physics.wheels]) / 100.0)},
            },
        }

        with open(OUTPUT, "w") as f:
            yaml.safe_dump(config, f, sort_keys=False)
        print(f"wrote {OUTPUT}")
    finally:
        vehicle.destroy()


if __name__ == "__main__":
    main()
