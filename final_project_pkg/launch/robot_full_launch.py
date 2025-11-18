#!/usr/bin/env python3
"""
robot_full_launch.py
Launch file cho final_project_pkg
Chạy 4 node: camera → sign → control → motor
Tương thích Arduino Mega + BTS7960 + xe 4 bánh vi sai
"""
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
def generate_launch_description():
    # === KHAI BÁO THAM SỐ (có thể override khi chạy) ===
    return LaunchDescription([
        # --- Camera Node ---
        Node(
            package='final_project_pkg',
            executable='camera_node',
            name='camera',
            output='screen',
            emulate_tty=True,
            parameters=[{
                'camera_id': 0,
                'frame_rate': 30.0
            }]
        ),
        # --- Sign Detection Node ---
        Node(
            package='final_project_pkg',
            executable='sign_node',
            name='sign_detector',
            output='screen',
            emulate_tty=True
        ),
        # --- Controller Node ---
        Node(
            package='final_project_pkg',
            executable='control_node',
            name='controller',
            output='screen',
            emulate_tty=True
        ),
        # --- Motor Driver Node (Arduino) ---
        Node(
            package='final_project_pkg',
            executable='motor_driver_node',
            name='motor_driver',
            output='screen',
            emulate_tty=True,
            parameters=[
                {
                    'serial_port': '/dev/ttyACM0',   # Linux
                    # 'serial_port': 'COM3',        # Windows (bỏ comment nếu dùng Win)
                    'baudrate': 115200,
                    'wheel_separation': 0.26,        # mét (đo thực tế)
                    'pwm_scale': 2000.0,              # 0.3 m/s → 255 PWM
                    'reconnect_interval': 2.0
                }
            ]
        ),
    ])