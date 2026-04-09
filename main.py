#!/usr/bin/env python3
import rospy
import cv2
import numpy as np
from sensor_msgs.msg import CompressedImage
from geometry_msgs.msg import Twist

# Import your custom modules
from user_recognition import UserRecognizer
from yolo_detector import YoloDetector
from miro_controller import MiroController

class MiroBrain:
    def __init__(self):
        rospy.init_node('miro_main_brain')

        # 1. Initialize Modules
        self.recognizer = UserRecognizer('owner.jpg')
        self.detector = YoloDetector()
        self.controller = MiroController()

        # 2. State Management
        # States: "SEARCHING", "LOCKED", "ARRIVED"
        self.state = "SEARCHING"
        self.target_id = None 

        # 3. ROS Publishers/Subscribers
        self.vel_pub = rospy.Publisher('/miro/control/cmd_vel', Twist, queue_size=1)
        self.image_sub = rospy.Subscriber("/miro/sensors/caml/compressed", 
                                          CompressedImage, self.callback, 
                                          queue_size=1, buff_size=2**24)

        rospy.loginfo("MIRO-E Brain Online. State: SEARCHING")

    def callback(self, msg):
        # Convert image
        np_arr = np.frombuffer(msg.data, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        h, w, _ = frame.shape

        # --- STEP 1: Object Detection (YOLO) ---
        detections = self.detector.get_tracks(frame)

        # --- STEP 2: State Logic ---
        if self.state == "SEARCHING":
            # Run Face Rec to find the owner among the YOLO detections
            is_owner, face_results = self.recognizer.process_frame(frame)
            
            if is_owner:
                # Find which YOLO box contains the recognized face
                for det in detections:
                    for face in face_results:
                        if face['is_owner']:
                            # Simple check: Is the face center inside the YOLO box?
                            fx, fy = (face['bbox'][0] + face['bbox'][2])/2, (face['bbox'][1] + face['bbox'][3])/2
                            bx1, by1, bx2, by2 = det['bbox']
                            if bx1 < fx < bx2 and by1 < fy < by2:
                                self.target_id = det['id']
                                self.state = "LOCKED"
                                rospy.loginfo(f"OWNER LOCKED: Tracking ID {self.target_id}")

        elif self.state == "LOCKED":
            # Only look for our specific target_id
            target_box = next((d['bbox'] for d in detections if d['id'] == self.target_id), None)

            if target_box is not None:
                # Calculate movement
                vel_msg, arrived = self.controller.calculate_velocity(target_box, w)
                self.vel_pub.publish(vel_msg)

                if arrived:
                    self.state = "ARRIVED"
                    self.vel_pub.publish(Twist()) # Force Stop
                    self.trigger_greeting()
            else:
                # Lost the target, go back to searching
                rospy.logwarn("Target Lost. Re-searching...")
                self.state = "SEARCHING"
                self.target_id = None

    def trigger_greeting(self):
        rospy.loginfo("ACTION: Reached user. Playing greeting...")
        # We will implement the Audio Streaming code here in the next step
        pass

if __name__ == '__main__':
    try:
        MiroBrain()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass