#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Range

class MiroController:
    def __init__(self):
        # Gain constants
        self.KP_ANGULAR = 0.005  # Turning sensitivity
        self.MAX_LINEAR = 0.15   # Slow, safe approach speed (m/s)
        
        # Stop distance in METERS
        self.STOP_THRESHOLD = 0.35 # Stop 35cm away from user
        
        # Internal state
        self.current_range = 1.0 # Default to 1m (far)
        
        # Sonar Subscriber
        self.sonar_sub = rospy.Subscriber("/miro/sensors/sonar", 
                                          Range, self._sonar_callback)

    def _sonar_callback(self, msg):
        """Updates the internal range from the nose sonar."""
        self.current_range = msg.range

    def calculate_velocity(self, target_bbox, frame_width):
        vel_msg = Twist()
        
        # 1. Heading (Angular Velocity) - Keep user centered
        center_x = (target_bbox[0] + target_bbox[2]) / 2
        error_x = center_x - (frame_width / 2)
        vel_msg.angular.z = -error_x * self.KP_ANGULAR

        # 2. Distance (Linear Velocity) - Use Sonar
        rospy.loginfo_throttle(1, f"Sonar Range: {self.current_range:.2f}m")
        
        if self.current_range > self.STOP_THRESHOLD:
            # If the user is far, move forward
            vel_msg.linear.x = self.MAX_LINEAR
        else:
            # If closer than 35cm, STOP and Signal Main Script
            vel_msg.linear.x = 0.0
            
        return vel_msg, (self.current_range <= self.STOP_THRESHOLD)