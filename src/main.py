#!/usr/bin/env python3
import rospy
import cv2
import numpy as np
from sensor_msgs.msg import CompressedImage
from geometry_msgs.msg import TwistStamped
from std_msgs.msg import Int16MultiArray  # For audio streaming

# Import custom modules
from user_recognition import UserRecognizer
from yolo_detector import YoloDetector
from miro_controller import MiroController
from audio_handler import MiroAudioHandler

class MiroBrain:
    def __init__(self):
        rospy.init_node('miro_main_brain')

        # 1. Initialize Modules
        self.recognizer = UserRecognizer('owner.jpg')
        self.detector = YoloDetector()
        self.controller = MiroController()
        self.audio_engine = MiroAudioHandler() # New Audio Handler

        # 2. State Management
        self.state = "SEARCHING"
        self.target_id = None 

        # 3. ROS Publishers/Subscribers
        self.vel_pub = rospy.Publisher('/miro/control/cmd_vel', TwistStamped, queue_size=1)
        self.audio_pub = rospy.Publisher('/miro/control/stream', Int16MultiArray, queue_size=10)
        
        self.image_sub = rospy.Subscriber("/miro/sensors/caml/compressed", 
                                          CompressedImage, self.callback, 
                                          queue_size=1, buff_size=2**24)

        rospy.loginfo("MIRO-E Brain Online. State: SEARCHING")

    def callback(self, msg):
        # Convert image
        np_arr = np.frombuffer(msg.data, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is None:
            return
        h, w, _ = frame.shape

        # --- STEP 1: Object Detection (YOLO) ---
        detections = self.detector.get_tracks(frame)

        # --- STEP 2: State Logic ---
        if self.state == "SEARCHING":
            is_owner, face_results = self.recognizer.process_frame(frame)
            
            if is_owner:
                for det in detections:
                    for face in face_results:
                        if face['is_owner']:
                            fx, fy = (face['bbox'][0] + face['bbox'][2])/2, (face['bbox'][1] + face['bbox'][3])/2
                            bx1, by1, bx2, by2 = det['bbox']
                            if bx1 < fx < bx2 and by1 < fy < by2:
                                self.target_id = det['id']
                                self.state = "LOCKED"
                                rospy.loginfo(f"OWNER LOCKED: Tracking ID {self.target_id}")

        elif self.state == "LOCKED":
            target_box = next((d['bbox'] for d in detections if d['id'] == self.target_id), None)

            if target_box is not None:
                # Calculate movement and check arrival via Sonar
                vel_msg, arrived = self.controller.calculate_velocity(target_box, w)
                self.vel_pub.publish(vel_msg)

                if arrived:
                    self.state = "ARRIVED"
                    self.vel_pub.publish(TwistStamped()) # Force Stop
                    self.trigger_greeting()
            else:
                rospy.logwarn("Target Lost. Re-searching...")
                self.state = "SEARCHING"
                self.target_id = None

    def trigger_greeting(self):
        """Generates greeting and streams it to the robot."""
        rospy.loginfo("ACTION: Reached user. Requesting Google TTS...")
        
        try:
            # 1. Generate the 8000Hz Mono WAV
            greeting_text = "Hello! Where would you like to be accompanied to?"
            wav_path = self.audio_engine.generate_greeting(greeting_text)
            
            rospy.loginfo("Streaming audio to MIRO-E...")
            # 2. Stream in chunks
            for chunk in self.audio_engine.get_raw_buffers(wav_path):
                # Convert raw bytes to signed 16-bit integers
                audio_data = np.frombuffer(chunk, dtype=np.int16)
                msg = Int16MultiArray(data=audio_data)
                self.audio_pub.publish(msg)
                
                # Small sleep to avoid saturating the robot's buffer
                # Based on 8000Hz, a 1024 frame chunk is ~0.128s of audio
                rospy.sleep(0.1) 
            
            rospy.loginfo("Greeting completed.")
            
            # After greeting, you could transition back to SEARCHING 
            # or move to a 'WAITING_FOR_INPUT' state.
            self.state = "COMPLETED" 

        except Exception as e:
            rospy.logerr(f"Audio Error: {e}")

if __name__ == '__main__':
    try:
        brain = MiroBrain()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass