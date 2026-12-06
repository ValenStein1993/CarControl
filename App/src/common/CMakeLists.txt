cmake_minimum_required(VERSION 3.8)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

project(common)

find_package(Python3 REQUIRED COMPONENTS Interpreter)

if(NOT DEFINED VEHICLE_CONFIG)
  message(WARNING "VEHICLE_CONFIG not set, using default")
  set(VEHICLE_CONFIG "${CMAKE_CURRENT_SOURCE_DIR}/config/templ_config_veh.yaml")
elseif(NOT EXISTS "${VEHICLE_CONFIG}")
  message(FATAL_ERROR "VEHICLE_CONFIG not found: ${VEHICLE_CONFIG}")
endif()

if(NOT DEFINED INTERFACE_CONFIG)
  message(WARNING "INTERFACE_CONFIG not set, using default")
  set(INTERFACE_CONFIG "${CMAKE_CURRENT_SOURCE_DIR}/config/templ_config_interface.yaml")
elseif(NOT EXISTS "${INTERFACE_CONFIG}")
  message(FATAL_ERROR "INTERFACE_CONFIG not found: ${INTERFACE_CONFIG}")
endif()

set(HEADER_FILE_VEH "${CMAKE_CURRENT_BINARY_DIR}/config/config_veh.hpp")
set(HEADER_FILE_INTERFACE "${CMAKE_CURRENT_BINARY_DIR}/config/config_interface.hpp")
set(SCRIPT_FILE "${CMAKE_CURRENT_SOURCE_DIR}/config/gen_config_hpp.py")

add_custom_command(
    OUTPUT "${HEADER_FILE_VEH}"
    COMMAND ${Python3_EXECUTABLE} "${SCRIPT_FILE}" "${VEHICLE_CONFIG}" "${HEADER_FILE_VEH}" config
    DEPENDS "${VEHICLE_CONFIG}" "${SCRIPT_FILE}"
    VERBATIM
    COMMENT "Generating config_veh.hpp from ${VEHICLE_CONFIG}"
)

add_custom_command(
    OUTPUT "${HEADER_FILE_INTERFACE}"
    COMMAND ${Python3_EXECUTABLE} "${SCRIPT_FILE}" "${INTERFACE_CONFIG}" "${HEADER_FILE_INTERFACE}" interf
    DEPENDS "${INTERFACE_CONFIG}" "${SCRIPT_FILE}"
    VERBATIM
    COMMENT "Generating config_interface.hpp from ${INTERFACE_CONFIG}"
)

add_custom_target(common_config_header ALL DEPENDS "${HEADER_FILE_VEH}" "${HEADER_FILE_INTERFACE}")

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(ament_index_cpp REQUIRED)
find_package(rclcpp REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(tf2_ros REQUIRED)
find_package(tf2 REQUIRED)
find_package(tf2_geometry_msgs REQUIRED)

add_library(common INTERFACE)

target_include_directories(common INTERFACE
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>
)

target_link_libraries(common INTERFACE
  ament_index_cpp::ament_index_cpp
  rclcpp::rclcpp
  nav_msgs::nav_msgs
  tf2_ros::tf2_ros
  tf2::tf2
  tf2_geometry_msgs::tf2_geometry_msgs
)

add_dependencies(common common_config_header)

# Install C++ headers
install(
  DIRECTORY include/
  DESTINATION include
)

install(
  FILES "${HEADER_FILE_VEH}" "${HEADER_FILE_INTERFACE}"
  DESTINATION include/common
)

install(FILES "${VEHICLE_CONFIG}"   DESTINATION share/common/config RENAME config_veh.yaml)
install(FILES "${INTERFACE_CONFIG}" DESTINATION share/common/config RENAME config_interface.yaml)

# Install shared configuration
install(
  DIRECTORY config/
  DESTINATION share/common/config
)

# Install interface library
install(
  TARGETS common
  EXPORT common_targets
)

install(
  DIRECTORY config/
  DESTINATION include/common
  FILES_MATCHING
  PATTERN "*.hpp"
)


ament_export_targets(common_targets)
ament_export_dependencies(ament_index_cpp rclcpp nav_msgs tf2 tf2_ros tf2_geometry_msgs)
ament_package()