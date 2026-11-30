"""Writer autonomous exploration: robot bring-up (base, LiDAR, EKF, SLAM) + Nav2 + frontier explorer."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    launch_dir = os.path.join(get_package_share_directory('living_map_base'), 'launch')
    return LaunchDescription([
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(launch_dir, 'robot.launch.py'))),
        # Nav2 and the explorer wait for SLAM to publish a first map and the map -> base_link transform
        TimerAction(period=8.0, actions=[
            IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(launch_dir, 'navigation.launch.py'))),
        ]),
        TimerAction(period=15.0, actions=[
            Node(package='living_map_base', executable='frontier_explorer', name='frontier_explorer',
                 output='screen'),
        ]),
    ])
