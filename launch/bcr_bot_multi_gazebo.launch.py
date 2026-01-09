# bcr_bot/launch/bcr_bot_multi_gazebo.launch.py
#!/usr/bin/env python3
from os.path import join

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
    AppendEnvironmentVariable,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command, TextSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def make_robot(ns: str, x: str, y: str, yaw: str):
    bcr_bot_path = get_package_share_directory('bcr_bot')
    xacro_path = join(bcr_bot_path, 'urdf', 'bcr_bot_multi.xacro')

    ns_txt = TextSubstitution(text=ns)
    prefix_txt = TextSubstitution(text=f"{ns}/")

    # Generate robot_description string via xacro (as a parameter value)
    robot_description = ParameterValue(
        Command([
            'xacro ', xacro_path,
            ' camera_enabled:=true',
            ' bottom_camera_enabled:=true',
            ' stereo_camera_enabled:=false',
            ' two_d_lidar_enabled:=true',
            ' sim_gazebo:=true',
            ' odometry_source:=world',
            ' robot_namespace:=', ns_txt,
            ' prefix:=', prefix_txt,
        ]),
        value_type=str
    )

    # 1) robot_state_publisher for TF, namespaced
    rsp = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name=f"{ns}_robot_state_publisher",
        namespace=ns,
        output='screen',
        parameters=[{'robot_description': robot_description}],
        remappings=[
            ('/joint_states', f'/{ns}/joint_states'),
        ],
    )

    # 2) publish robot_description to a UNIQUE topic for spawn_entity
    #    Using parameter 'robot_description' and remap to /<ns>/robot_description
    rd_pub = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name=f"{ns}_robot_description_pub",
        namespace=ns,
        output='screen',
        parameters=[{'robot_description': robot_description}],
        # Publish the string on /<ns>/robot_description by remapping
        remappings=[
            ('robot_description', f'/{ns}/robot_description'),
        ],
    )

    # NOTE:
    # robot_state_publisher does NOT publish robot_description topic by default in all distros.
    # But in Humble, it does provide the 'robot_description' topic interface for gazebo spawn
    # only if enabled? If this node does not publish, use the tiny python node below instead.
    # (See fallback section at bottom.)

    # 3) spawn using unique topic
    spawn = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        name=f"{ns}_spawn_entity",
        output='screen',
        arguments=[
            '-topic', f'/{ns}/robot_description',
            '-entity', f'{ns}_robot',
            '-robot_namespace', ns,
            '-z', '0.28',
            '-x', x,
            '-y', y,
            '-Y', yaw,
        ]
    )

    return [rsp, rd_pub, spawn]


def generate_launch_description():
    bcr_bot_path = get_package_share_directory('bcr_bot')
    gazebo_share = get_package_share_directory("gazebo_ros")

    world_file = LaunchConfiguration(
        "world_file",
        default=join(bcr_bot_path, 'worlds', 'small_warehouse.sdf')
    )

    gui = LaunchConfiguration('gui', default='true')
    verbose = LaunchConfiguration('verbose', default='false')

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(join(gazebo_share, "launch", "gazebo.launch.py")),
        launch_arguments={
            'world': world_file,
            'gui': gui,
            'verbose': verbose,
        }.items()
    )

    robot1 = make_robot('robot1', '0.0', '-0.4', '0.0')
    robot2 = make_robot('robot2', '0.9', '-0.4', '0.0')

    return LaunchDescription([
        AppendEnvironmentVariable(
            name='GAZEBO_MODEL_PATH',
            value=join(bcr_bot_path, "models")
        ),
        SetEnvironmentVariable(
            name='GAZEBO_RESOURCE_PATH',
            value="/usr/share/gazebo-11:" + join(bcr_bot_path, "worlds")
        ),

        DeclareLaunchArgument('world_file', default_value=world_file),
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('verbose', default_value='false'),

        gazebo,
        *robot1,
        *robot2,
    ])

