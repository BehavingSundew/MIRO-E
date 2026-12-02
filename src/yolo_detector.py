import cv2
import numpy as np
from ultralytics import YOLO

class YoloDetector:
    def __init__(self, model_name='yolov8n.pt'):
        # We use 'n' (nano) for high FPS on laptops
        self.model = YOLO(model_name)
        # We only care about the 'person' class (index 0 in COCO)
        self.target_class = 0 

    def get_tracks(self, frame):
        # run track() to maintain ID consistency across frames
        results = self.model.track(frame, persist=True, classes=[self.target_class], verbose=False)
        
        detections = []
        if results[0].boxes.id is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            ids = results[0].boxes.id.cpu().numpy().astype(int)
            
            for box, track_id in zip(boxes, ids):
                # box = [x1, y1, x2, y2]
                detections.append({
                    "id": track_id,
                    "bbox": box,
                    "center": (int((box[0]+box[2])/2), int((box[1]+box[3])/2))
                })
        return detections