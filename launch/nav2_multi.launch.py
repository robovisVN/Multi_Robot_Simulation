#!/usr/bin/env python3
import os
from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace


def amcl_node(use_sim_time, ns: str):
    return Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'tf_broadcast': True,
            'global_frame_id': 'map',
            # AMCL phải dùng đúng frame thực tế của robot
            'odom_frame_id': f'{ns}/odom',
            'base_frame_id': f'{ns}/base_link',
            'scan_topic': f'/{ns}/scan',
        }],
        remappings=[
            ('map', '/map'),
            ('/initialpose', 'initialpose'),  # -> /robotX/initialpose
        ],
    )


def lifecycle_manager_for(nodes, use_sim_time, name):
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
    return GroupAction([
        PushRosNamespace(ns),

        amcl_node(use_sim_time, ns),

        lifecycle_manager_for(
            nodes=['amcl'],
            use_sim_time=use_sim_time,
            name='lifecycle_manager_amcl'
        ),
    ])


def generate_launch_description():
    pkg_bcr = get_package_share_directory('bcr_bot')
    pkg_nav2 = get_package_share_directory('nav2_bringup')

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    map_yaml = LaunchConfiguration('map', default=os.path.join(pkg_bcr, 'config', 'bcr_map.yaml'))

    # map_server global
    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'yaml_filename': map_yaml,
        }],
    )

    lifecycle_map = lifecycle_manager_for(
        nodes=['map_server'],
        use_sim_time=use_sim_time,
        name='lifecycle_manager_map'
    )

    # RViz
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', os.path.join(pkg_nav2, 'rviz', 'nav2_default_view.rviz')],
        parameters=[{'use_sim_time': use_sim_time}],
    )

    # IMPORTANT: static TF phải ở GLOBAL (không PushRosNamespace)
    map_to_robot1_odom = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='map_to_robot1_odom',
        output='screen',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'robot1/odom'],
        parameters=[{'use_sim_time': use_sim_time}],
    )

    map_to_robot2_odom = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='map_to_robot2_odom',
        output='screen',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'robot2/odom'],
        parameters=[{'use_sim_time': use_sim_time}],
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('map', default_value=os.path.join(pkg_bcr, 'config', 'bcr_map.yaml')),

        map_server,
        lifecycle_map,

        # static TF global (giống launch 1 robot, chỉ khác child frame)
        map_to_robot1_odom,
        map_to_robot2_odom,

        rviz,

        robot_group('robot1', use_sim_time),
        robot_group('robot2', use_sim_time),
    ])

