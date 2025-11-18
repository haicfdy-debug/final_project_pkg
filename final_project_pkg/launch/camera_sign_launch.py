from launch import LaunchDescription
from launch_ros.actions import Node
def generate_launch_description():
    ld = LaunchDescription()
    # Camera Node - publish image_raw
    camera_node = Node(
        package="my_py_pkg",
        executable="camera_node",
        output="screen"
    )
    # Sign Node - subscribe image_raw, publish turn_right
    sign_node = Node(
        package="my_py_pkg",
        executable="sign_node",
        output="screen"
    )
    # Add các node vào launch description
    ld.add_action(camera_node)
    ld.add_action(sign_node)
    return ld