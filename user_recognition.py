#!/usr/bin/env python3
import rospy
import cv2
import numpy as np
from insightface.app import FaceAnalysis
from sensor_msgs.msg import CompressedImage

class MiroDirectRecognition:
    def __init__(self, owner_image_path):
        rospy.init_node('miro_insight_recognition', anonymous=True)
        
        # 1. Initialize InsightFace (Buffalo_L)
        # Using CPU provider as per terminal logs
        self.app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        
        # 2. Load Owner Reference
        rospy.loginfo(f"Targeting owner image: {owner_image_path}")
        owner_img = cv2.imread(owner_image_path)
        if owner_img is None:
            rospy.logerr(f"CRITICAL: Could not find {owner_image_path} in current directory!")
            return

        faces = self.app.get(owner_img)
        if not faces:
            rospy.logerr("CRITICAL: No face detected in the reference photo. Use a clearer shot.")
            return
        
        self.owner_embedding = faces[0].normed_embedding
        
        # 3. Research Parameters
        self.SIM_THRESHOLD = 0.60  # Adjust between 0.55 and 0.70
        self.DET_THRESHOLD = 0.50  # Face detection confidence
        self.last_log_time = rospy.Time.now()

        # 4. DIRECT SUBSCRIPTION
        # Updated to match'rostopic list' output
        self.sub = rospy.Subscriber("/miro/sensors/caml/compressed", 
                                    CompressedImage, self.callback, queue_size=1, buff_size=2**24)
        
        rospy.loginfo(">> SYSTEM ONLINE: Listening to /miro/image_raw/compressed")
        rospy.loginfo(">> Visual Debug Window will open upon first frame receipt.")

    def callback(self, msg):
        try:
            # Convert Compressed ROS Image to OpenCV
            np_arr = np.frombuffer(msg.data, np.uint8)
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            # Optional: Mirror the frame for easier testing
            # frame = cv2.flip(frame, 1) 

            # Run AI Inference
            faces = self.app.get(frame)
            owner_detected = False

            for face in faces:
                if face.det_score < self.DET_THRESHOLD:
                    continue

                # Calculate Identity Match (Cosine Similarity)
                sim = np.dot(self.owner_embedding, face.normed_embedding)

                # Visual Feedback Logic
                bbox = face.bbox.astype(int)
                if sim > self.SIM_THRESHOLD:
                    color = (0, 255, 0) # GREEN for Owner
                    label = f"OWNER: {sim:.2f}"
                    owner_detected = True
                else:
                    color = (0, 0, 255) # RED for Unknown
                    label = f"Unknown: {sim:.2f}"

                # Draw Bounding Box
                cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
                cv2.putText(frame, label, (bbox[0], bbox[1]-10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            # Throttle terminal logging to 1 message per second
            if owner_detected and (rospy.Time.now() - self.last_log_time).to_sec() > 1.0:
                rospy.loginfo("STATE: Owner recognized.")
                self.last_log_time = rospy.Time.now()

            # Show the "Robot's View"
            cv2.imshow("MIRO-E Vision Debug", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                rospy.signal_shutdown("User exit")

        except Exception as e:
            rospy.logerr(f"Callback Error: {e}")

if __name__ == '__main__':
    try:
        # Ensure owner.jpg is in the same folder
        MiroDirectRecognition('owner.jpg')
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
    cv2.destroyAllWindows()