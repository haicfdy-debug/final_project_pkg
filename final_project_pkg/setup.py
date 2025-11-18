from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'final_project_pkg'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/robot_full_launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='yourname',
    maintainer_email='your@email.com',
    description='Final project nodes',
    license='MIT',
    entry_points={
        'console_scripts': [
            'camera_node = final_project_pkg.camera_node:main',
            'sign_node = final_project_pkg.sign_node:main',
            'control_node = final_project_pkg.control_node:main',
            'motor_driver_node = final_project_pkg.motor_driver_node:main',
        ],
    },
)
