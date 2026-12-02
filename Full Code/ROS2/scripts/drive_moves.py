#!/usr/bin/env python3
"""Drive a short sequence of straight moves through /cmd_vel (base_bridge must be running).

Usage inside the container: python3 /ws/scripts/drive_moves.py [speed_m_s] [seconds] [repeats]
Each repeat drives forward then backward for the given time, with a pause in between, so the
robot ends near its start. Used to give SLAM some motion without turning.
"""
import sys
import time

import rclpy
from geometry_msgs.msg import Twist


def main():
    speed = float(sys.argv[1]) if len(sys.argv) > 1 else 0.2
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    repeats = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    rclpy.init()
    node = rclpy.create_node('drive_moves')
    pub = node.create_publisher(Twist, 'cmd_vel', 10)
    time.sleep(1.0)  # let the publisher connect

    def drive(v, duration):
        msg = Twist()
        msg.linear.x = v
        end = time.time() + duration
        while time.time() < end:
            pub.publish(msg)
            time.sleep(0.05)

    try:
        for i in range(repeats):
            for label, v in (('forward', speed), ('backward', -speed)):
                print(f'{i + 1}/{repeats} {label}', flush=True)
                drive(v, seconds)
                drive(0.0, 1.5)  # stop and let SLAM catch up
    finally:
        drive(0.0, 0.5)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
