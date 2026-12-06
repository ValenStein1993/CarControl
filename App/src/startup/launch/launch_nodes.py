import os
import yaml
import numpy as np

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.parameter_descriptions import ParameterValue

LOG_LEVEL = 'INFO'
DEBUG = True

def generate_launch_description():
    config_dir = os.path.join(get_package_share_directory('common'), 'config')
    with open(os.path.join(config_dir, 'config_veh.yaml'), 'r') as f:
        config_veh = yaml.safe_load(f)
    with open(os.path.join(config_dir, 'config_interface.yaml'), 'r') as f:
        config_interf = yaml.safe_load(f)

    return LaunchDescription([
        DeclareLaunchArgument('x_target', default_value='0.0'),
        DeclareLaunchArgument('y_target', default_value='0.0'),
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=[str(config_veh['sensors']['lidar']['pos_chassis']['x']), 
                       str(config_veh['sensors']['lidar']['pos_chassis']['y']), 
                       str(config_veh['sensors']['lidar']['pos_chassis']['z']), 
                       '0.0', '0.0', '0.0', 
                       config_interf['frames']['vehicle']['chassis'], 
                       config_interf['frames']['vehicle']['lidar']]
        ),
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=[str(config_veh['sensors']['imu']['pos_chassis']['x']), 
                       str(config_veh['sensors']['imu']['pos_chassis']['y']), 
                       str(config_veh['sensors']['imu']['pos_chassis']['z']), 
                       '0.0', '0.0', '0.0', 
                       config_interf['frames']['vehicle']['chassis'], 
                       config_interf['frames']['vehicle']['imu']]
        ),
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=[str(0.5 * (config_veh['vehicle']['chassis']['main']['length'] + config_veh['vehicle']['chassis']['front']['length'])), 
                       '0.0', '0.0', 
                       '0.0', '0.0', '0.0', 
                       config_interf['frames']['vehicle']['chassis'], 
                       config_interf['frames']['vehicle']['front_axle']]
        ),
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=[str(-0.5 * (config_veh['vehicle']['wheelbase'] - config_veh['vehicle']['chassis']['front']['length'])), 
                        '0.0', '0.0', 
                        '0.0', '0.0', '0.0', 
                        config_interf['frames']['vehicle']['chassis'], 
                        config_interf['frames']['vehicle']['rear_axle']]
        ),
        Node(
            package='odometry',
            executable='odometry',
            parameters=[{
                'use_sim_time': True,
            }],
            arguments=[
                '--ros-args',
                '--log-level', LOG_LEVEL,
            ],
        ),
        Node(
            package='planner',
            executable='planner',
            parameters=[{
                'use_sim_time': True,
                'x_target': ParameterValue(LaunchConfiguration('x_target'), value_type=float),
                'y_target': ParameterValue(LaunchConfiguration('y_target'), value_type=float),
                'debug': DEBUG
            }],
            arguments=[
                '--ros-args',
                '--log-level', LOG_LEVEL,
            ],
        ),
        Node(
            package='costmap',
            executable='costmap',
            parameters=[{
                'use_sim_time': True,
                'debug': DEBUG
            }],
            arguments=[
                '--ros-args',
                '--log-level', LOG_LEVEL,
            ],
        ),
        Node(
            package='cartographer_ros',
            executable='cartographer_node',
            parameters=[{
                'use_sim_time': True, 
                }],
            arguments=[
                '-configuration_directory', config_dir,
                '-configuration_basename', 'config_cartographer.lua',
                '--ros-args',
                '-r', 'tracked_pose:=/tracked_pose', 
                '-r', 'scan:=/sensors/lidar'
            ],
        ),
        Node(
            package='cartographer_ros',
            executable='cartographer_occupancy_grid_node',
            parameters=[{
                'use_sim_time': True, 
                }],
            arguments=[
                '-resolution', str(config_veh['map']['resolution']),
                '-publish_period_sec', '1.0',
                '-include_frozen_submaps', 'true',
                '-include_unfrozen_submaps', 'true',
                '-occupancy_grid_topic', '/occupancy_grid',
                '--ros-args',
                '-r', '/map:=/occupancy_grid',
            ],
        ),
        Node(
            package='controller',
            executable='controller',
            parameters=[{
                'use_sim_time': True,
                'debug': DEBUG
            }],
            arguments=[
                '--ros-args',
                '--log-level', LOG_LEVEL,
            ],
        ),
    ])

    