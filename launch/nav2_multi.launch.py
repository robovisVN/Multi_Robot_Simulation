#!/usr/bin/env python3
import os
from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace


def amcl_node(use_sim_time, base_frame: str, odom_frame: str, scan_topic: str):
    return Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'tf_broadcast': True,
            'global_frame_id': 'map',
            'odom_frame_id': odom_frame,
            'base_frame_id': base_frame,
            'scan_topic': scan_topic,
        }],
        remappings=[
            ('map', '/map'),
            ('/initialpose', 'initialpose'),
        ],
    )


def lifecycle_manager_for(nodes, use_sim_time, name='lifecycle_manager'):
    return Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name=name,
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'autostart': True,
            'node_names': nodes,
        }],
    )


def robot_group(ns: str, use_sim_time):
    base_frame = f'{ns}/base_link'
    odom_frame = f'{ns}/odom'
    scan_topic = f'/{ns}/scan'

    return GroupAction([
        PushRosNamespace(ns),
        amcl_node(use_sim_time, base_frame, odom_frame, scan_topic),
        lifecycle_manager_for(['amcl'], use_sim_time, name='lifecycle_manager_amcl'),
    ])


def generate_launch_description():
    pkg_bcr = get_package_share_directory('bcr_bot')
    pkg_nav2 = get_package_share_directory('nav2_bringup')

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    map_yaml = LaunchConfiguration('map', default=os.path.join(pkg_bcr, 'config', 'bcr_map.yaml'))

    # Map server global
    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time, 'yaml_filename': map_yaml}],
    )

    lifecycle_map = lifecycle_manager_for(['map_server'], use_sim_time, name='lifecycle_manager_map')

    # RViz (dùng config mặc định của nav2)
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', os.path.join(pkg_nav2, 'rviz', 'nav2_default_view.rviz')],
        parameters=[{'use_sim_time': use_sim_time}],
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('map', default_value=os.path.join(pkg_bcr, 'config', 'bcr_map.yaml')),

        map_server,
        lifecycle_map,
        rviz,

        robot_group('robot1', use_sim_time),
        robot_group('robot2', use_sim_time),
    ])

