from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def nodes(context):
    ports = {s: LaunchConfiguration(s + "_port").perform(context) for s in ("left", "right")}
    if not all(ports.values()) or len({Path(p).resolve() for p in ports.values()}) != 2:
        raise ValueError("Use two distinct USB ports")
    return [Node(package="embodiedband_ros", executable="bridge", output="screen",
                 name="xj002_" + side, parameters=[{"side": side, "port": port}])
            for side, port in ports.items()]


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument("left_port"),
                              DeclareLaunchArgument("right_port"),
                              OpaqueFunction(function=nodes)])
