cmake_minimum_required(VERSION 3.16)
project(embodiedband_ros)
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/EmgBlock.msg" "msg/ImuBlock.msg" "msg/BandStatus.msg"
  DEPENDENCIES std_msgs)
ament_export_dependencies(rosidl_default_runtime)
install(PROGRAMS scripts/bridge.py DESTINATION lib/${PROJECT_NAME} RENAME bridge)
install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
install(FILES LICENSE DESTINATION share/${PROJECT_NAME})
ament_package()
