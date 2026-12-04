import time
import carla

client = carla.Client("localhost", 2000)
client.set_timeout(60.0)                      
print("Server version:", client.get_server_version())

world = client.load_world("Town05")
bp_lib = world.get_blueprint_library()

# spawn a car at the first spawn point and let CARLA's autopilot drive it
vehicle = world.spawn_actor(bp_lib.find("vehicle.tesla.model3"),
                            world.get_map().get_spawn_points()[0])
vehicle.set_autopilot(True)

# attach a LiDAR on the roof and count the points it delivers
lidar_bp = bp_lib.find("sensor.lidar.ray_cast")
lidar_bp.set_attribute("range", "50")
lidar_bp.set_attribute("role_name", "lidar")
lidar_bp.set_attribute("ros_name", "lidar")
lidar = world.spawn_actor(lidar_bp, carla.Transform(carla.Location(z=2.0)), attach_to=vehicle)
lidar.enable_for_ros()                        
lidar.listen(lambda m: print(f"  lidar frame {m.frame}: {len(m)} points"))

try:
    while True:                               
        loc = vehicle.get_location()
        print(f"car at x={loc.x:.1f} y={loc.y:.1f}, speed={vehicle.get_velocity().length():.1f} m/s")
        time.sleep(1)
finally:
    lidar.destroy()
    vehicle.destroy()