from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from launch_ros.parameter_descriptions import ParameterValue

SIDES = ("left", "right")
DEFAULTS = {"transport": "", "port": "", "address": ""}


def nodes(context):
    from embodiedband import Band, PAIR_TRANSPORTS

    default = LaunchConfiguration("transport").perform(context)
    settings = {}
    for side in SIDES:
        args = {key: LaunchConfiguration(side+"_"+key).perform(context) for key in DEFAULTS}
        args["transport"] = args["transport"] or default
        settings[side] = args
    modes = {args["transport"] for args in settings.values()}
    if len(modes) != 1 or not modes.issubset(PAIR_TRANSPORTS):
        raise ValueError("Dual recording requires two USB bands or two ordinary Wi-Fi bands")
    for args in settings.values():
        Band.connect(**args)  # validate the complete selection before opening any port
    if modes == {"wifi"}:
        addresses = {side: args["address"].lower().replace(":", "").replace("-", "")
                     for side, args in settings.items()}
        if len(set(addresses.values())) != 2:
            raise ValueError("Use separate STA addresses")
        params = {side+"_address": ParameterValue(mac, value_type=str)
                  for side, mac in addresses.items()}
        return [Node(package="embodiedband_ros", executable="bridge", output="screen",
                     name="xj002_wifi_pair", parameters=[{"transport": "wifi", **params}])]
    if len({Path(args["port"]).resolve() for args in settings.values()}) != 2:
        raise ValueError("Use separate USB ports")
    return [Node(package="embodiedband_ros", executable="bridge", output="screen",
                 name="xj002_"+side, parameters=[{"side": side, "port": args["port"]}])
            for side, args in settings.items()]


def generate_launch_description():
    args = [DeclareLaunchArgument(side+"_"+key, default_value=default)
            for side in SIDES for key, default in DEFAULTS.items()]
    return LaunchDescription([DeclareLaunchArgument("transport", default_value="usb",
                                                    choices=["usb", "wifi"]),
                              *args, OpaqueFunction(function=nodes)])
