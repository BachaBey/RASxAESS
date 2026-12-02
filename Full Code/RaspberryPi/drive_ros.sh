#!/usr/bin/env bash
# Drive the robot by keyboard through ROS (/cmd_vel) while the ROS stack runs in the container.
# Use this instead of serial_drive.py whenever robot.launch.py / command_post_test.launch.py is running
# (base_bridge then owns the ESP32 port). Keys: i forward, , back, k stop, j / l turn, q / z faster / slower.
exec docker exec -it living_map_ros bash -ic \
  "ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.15 -p turn:=0.5"
