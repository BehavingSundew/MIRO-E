#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import Twist

class MiroController:
    def __init__(self):
        # Gain constants (Proportional Control)
        self.KP_LINEAR = 0.001  # Adjust for speed
        self.KP_ANGULAR = 0.005 # Adjust for turning sharpness
        self.MAX_LINEAR = 0.3   # Max m/s
        self.STOP_DIST_PIXELS = 400 # Height of bounding box when "reached"

    def calculate_velocity(self, target_bbox, frame_width):
        """
        Calculates Twist message based on YOLO bounding box.
        target_bbox: [x1, y1, x2, y2]
        """
        vel_msg = Twist()
        
        # 1. Heading (Angular Velocity)
        center_x = (target_bbox[0] + target_bbox[2]) / 2
        error_x = center_x - (frame_width / 2)
        vel_msg.angular.z = -error_x * self.KP_ANGULAR

        # 2. Distance (Linear Velocity)
        box_height = target_bbox[3] - target_bbox[1]
        
        if box_height < self.STOP_DIST_PIXELS:
            # Move forward if not close enough
            vel_msg.linear.x = self.MAX_LINEAR
        else:
            # STOP
            vel_msg.linear.x = 0.0
            
        return vel_msg