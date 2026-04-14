#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import TwistStamped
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
        # 1. Create a TwistStamped message
        vel_msg = TwistStamped()
        
        # 2. Add the Header (This is what the robot is looking for)
        vel_msg.header.stamp = rospy.Time.now()
        vel_msg.header.frame_id = "miro_base" # Or "base_link"

        # 3. Heading (Angular)
        center_x = (target_bbox[0] + target_bbox[2]) / 2
        error_x = center_x - (frame_width / 2)
        vel_msg.twist.angular.z = -error_x * self.KP_ANGULAR

        # 4. Distance (Linear)
        if self.current_range > self.STOP_THRESHOLD:
            vel_msg.twist.linear.x = self.MAX_LINEAR
        else:
            vel_msg.twist.linear.x = 0.0
            
        return vel_msg, (self.current_range <= self.STOP_THRESHOLD)