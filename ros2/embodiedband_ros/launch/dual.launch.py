from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from launch_ros.parameter_descriptions import ParameterValue

SIDES = ("left", "right")
DEFAULTS = {"transport": "usb", "port": "", "address": ""}


def nodes(context):
    from embodiedband import Band
    settings = {}
    ports, addresses = set(), set()
    for side in SIDES:
        args = {key: LaunchConfiguration(side+"_"+key).perform(context) for key in DEFAULTS}
        # Validate both selections before starting either process. No I/O here.
        Band.connect(**args)
        if args["port"]:
            port = Path(args["port"]).resolve()
            if port in ports:
                raise ValueError("Use separate serial ports")
            ports.add(port)
        if args["address"]:
            address = args["address"].lower().replace(":", "").replace("-", "")
            if address in addresses:
                raise ValueError("Use separate band addresses")
            addresses.add(address)
        settings[side] = args
    if all(args["transport"] == "wifi" for args in settings.values()):
        raise ValueError("Only one Wi-Fi UDP receiver per host. Use a second host or a different link.")
    return [Node(package="embodiedband_ros", executable="bridge", output="screen",
                 name="xj002_" + side, parameters=[{
                     "side": side, **{key: ParameterValue(value, value_type=str)
                                     for key, value in args.items() if value}}])
            for side, args in settings.items()]


def generate_launch_description():
    args = [DeclareLaunchArgument(side+"_"+key, default_value=default)
            for side in SIDES for key, default in DEFAULTS.items()]
    return LaunchDescription([*args, OpaqueFunction(function=nodes)])
