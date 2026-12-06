import os
import yaml

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import SetEnvironmentVariable, IncludeLaunchDescription, ExecuteProcess, DeclareLaunchArgument
from launch.conditions import UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution, LaunchConfiguration, PythonExpression
from launch_ros.substitutions import FindPackageShare

x_init = -1.125
y_init = -1.35
yaw_init = 1.57
x_target = 1.125
y_target = 1.35

def generate_launch_description():
    config_abs = os.path.join(get_package_share_directory('common'), 'model', 'config_interface.yaml')
    with open(config_abs, 'r') as f:
        config_interf = yaml.safe_load(f)

    model_abs = get_package_share_directory('model')
    startup_abs = get_package_share_directory('startup_sim')

    world_abs = os.path.join(model_abs, 'src', 'maze_world_demo.sdf')
    carmodel_abs = os.path.join(model_abs, 'src', 'carmodel.sdf')

    plugin_lib_abs = os.path.join(get_package_share_directory('gazebo_msg_bridge'), 'install', 'gazebo_msg_bridge', 'lib')
    ros_gz_sim_pkg_path = get_package_share_directory('ros_gz_sim')
    gz_launch_path = PathJoinSubstitution([ros_gz_sim_pkg_path, 'launch', 'gz_sim.launch.py'])
    gz_spawn_model_path = PathJoinSubstitution([ros_gz_sim_pkg_path, 'launch', 'gz_spawn_model.launch.py'])

    headless = LaunchConfiguration('headless')
    headless_flag = PythonExpression(["'--headless-rendering' if '", headless, "' == 'true' else ''"])

    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false',
                              description='run without GUI tools and with EGL headless rendering'),
        SetEnvironmentVariable('GZ_SIM_PLUGIN_PATH', plugin_lib_abs),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_launch_path),
            launch_arguments={
                'gz_args': ['-s -r ', headless_flag, f' "{world_abs}"'],
                'on_exit_shutdown': 'True'
            }.items(),
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_spawn_model_path),
            launch_arguments={
                'world': 'maze_world_demo',
                'file': carmodel_abs,
                'entity_name': 'CarModel',
                'x': f"{x_init}",
                'y': f"{y_init}",
                'z': '0.0',
                'Y': f"{yaw_init}",
            }.items(),
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=[
                '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'
            ],
            output='screen',
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=[
                f"{config_interf['topics']['sensors']['imu']}@sensor_msgs/msg/Imu[gz.msgs.IMU"
            ],
            output='screen',
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=[
                f"{config_interf['topics']['sensors']['lidar']}@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan"
            ],
            output='screen',
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=[
                f"{config_interf['topics']['motionControl']}@geometry_msgs/msg/Twist]gz.msgs.Twist"
            ],
            output='screen',
        ),
        Node(
            condition=UnlessCondition(headless),
            package='rviz2',
            executable='rviz2',
            name='rviz',
            parameters=[
                {'use_sim_time': True}
            ],
            arguments=[
                '-d',
                os.path.join(startup_abs, 'src', 'monitor.rviz')
            ]
        ),
        ExecuteProcess(
            condition=UnlessCondition(headless),
            cmd=[
                'ros2', 'run', 'plotjuggler', 'plotjuggler',
                '-l', os.path.join(startup_abs, 'src', 'debug_monitor.xml')
            ],
            output='screen'),
        Node(
            package='foxglove_bridge',
            executable='foxglove_bridge',
            parameters=[{
                'port': 8765,
                'address': '0.0.0.0',
                'use_sim_time': True,
            }],
        )
    ])
