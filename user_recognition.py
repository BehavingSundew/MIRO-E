import cv2
import numpy as np
from insightface.app import FaceAnalysis

class UserRecognizer:
    def __init__(self, owner_image_path, sim_threshold=0.60, det_threshold=0.50):
        # 1. Initialize InsightFace
        self.app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        
        # 2. Settings
        self.SIM_THRESHOLD = sim_threshold
        self.DET_THRESHOLD = det_threshold
        
        # 3. Load and Encode Owner
        self.owner_embedding = self._get_owner_embedding(owner_image_path)

    def _get_owner_embedding(self, path):
        img = cv2.imread(path)
        if img is None:
            raise FileNotFoundError(f"Could not find owner image at {path}")
        
        faces = self.app.get(img)
        if not faces:
            raise ValueError("No face detected in owner reference image.")
        
        # Return the normed embedding of the first face found
        return faces[0].normed_embedding

    def process_frame(self, frame):
        """
        Analyzes a frame and returns detection data.
        Returns: (owner_detected, detections_list)
        """
        faces = self.app.get(frame)
        owner_detected = False
        detections = []

        for face in faces:
            if face.det_score < self.DET_THRESHOLD:
                continue

            # Calculate Identity Match
            sim = np.dot(self.owner_embedding, face.normed_embedding)
            is_owner = sim > self.SIM_THRESHOLD
            
            if is_owner:
                owner_detected = True

            # Store useful data for the main script
            detections.append({
                "bbox": face.bbox.astype(int),
                "sim": sim,
                "is_owner": is_owner
            })

        return owner_detected, detections