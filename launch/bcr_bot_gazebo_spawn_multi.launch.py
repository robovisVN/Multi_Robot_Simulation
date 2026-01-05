# bcr_bot/launch/bcr_bot_gazebo_spawn.launch.py
#!/usr/bin/env python3
from os.path import join

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    bcr_bot_path = get_package_share_directory('bcr_bot')
    xacro_path = join(bcr_bot_path, 'urdf', 'bcr_bot.xacro')

    # args
    robot_namespace = LaunchConfiguration("robot_namespace", default="bcr_bot")
    position_x = LaunchConfiguration("position_x", default="0.0")
    position_y = LaunchConfiguration("position_y", default="-0.4")
    orientation_yaw = LaunchConfiguration("orientation_yaw", default="0.0")

    camera_enabled = LaunchConfiguration("camera_enabled", default="true")
    bottom_camera_enabled = LaunchConfiguration("bottom_camera_enabled", default="true")
    stereo_camera_enabled = LaunchConfiguration("stereo_camera_enabled", default="false")
    two_d_lidar_enabled = LaunchConfiguration("two_d_lidar_enabled", default="true")
    odometry_source = LaunchConfiguration("odometry_source", default="world")

    # prefix = "<ns>/"
    prefix_expr = PythonExpression(['"', robot_namespace, '/"'])

    # IMPORTANT: unique node name per robot
    rsp_name = PythonExpression(['"', robot_namespace, '_robot_state_publisher"'])

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name=rsp_name,
        namespace=robot_namespace,   # IMPORTANT: isolate params/topics
        output='screen',
        parameters=[
            {
                'robot_description': ParameterValue(
                    Command([
                        'xacro ', xacro_path,
                        ' camera_enabled:=', camera_enabled,
                        ' bottom_camera_enabled:=', bottom_camera_enabled,
                        ' stereo_camera_enabled:=', stereo_camera_enabled,
                        ' two_d_lidar_enabled:=', two_d_lidar_enabled,
                        ' sim_gazebo:=true',
                        ' odometry_source:=', odometry_source,
                        ' robot_namespace:=', robot_namespace,
                        ' prefix:=', prefix_expr,
                    ]),
                    value_type=str
                )
            },
        ],
        remappings=[
            ('/joint_states', PythonExpression(['"', robot_namespace, '/joint_states"'])),
        ]
    )

    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        name=PythonExpression(['"', robot_namespace, '_spawn_entity"']),
        output='screen',
        arguments=[
            '-topic', '/robot_description',
            '-entity', PythonExpression(['"', robot_namespace, '_robot"']),
            '-robot_namespace', robot_namespace,
            '-z', '0.28',
            '-x', position_x,
            '-y', position_y,
            '-Y', orientation_yaw,
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument("robot_namespace", default_value="bcr_bot"),
        DeclareLaunchArgument("position_x", default_value="0.0"),
        DeclareLaunchArgument("position_y", default_value="-0.4"),
        DeclareLaunchArgument("orientation_yaw", default_value="0.0"),

        DeclareLaunchArgument("camera_enabled", default_value="true"),
        DeclareLaunchArgument("bottom_camera_enabled", default_value="true"),
        DeclareLaunchArgument("stereo_camera_enabled", default_value="false"),
        DeclareLaunchArgument("two_d_lidar_enabled", default_value="true"),
        DeclareLaunchArgument("odometry_source", default_value="world"),

        robot_state_publisher,
        spawn_entity
    ])

