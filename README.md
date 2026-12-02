# MIRO-E

Companion robot control pipeline for visually impaired users using **ROS (`rospy`)**, **YOLOv8**, **InsightFace**, and **chunked TTS audio streaming**.

## Overview

MIRO-E runs a state-driven perception-to-action loop (`SEARCHING` → `LOCKED` → `ARRIVED` → `COMPLETED`):

1. **Detect & Track (`yolo_detector.py`):** Tracks people across frames (`yolov8n.pt`, COCO class `0`) from `/miro/sensors/caml/compressed` to maintain consistent track IDs.
2. **Verify Owner (`user_recognition.py`):** Uses InsightFace (`buffalo_l`) to match detected faces against a reference owner embedding (`owner.jpg`).
3. **Approach Safely (`miro_controller.py`):** Publishes `TwistStamped` velocity commands to `/miro/control/cmd_vel` to center the target horizontally while monitoring `/miro/sensors/sonar` and stopping at `0.35 m`.
4. **Greet via Audio Stream (`audio_handler.py`):** Generates speech via `gTTS`, resamples it with `pydub` to **8 kHz, mono, 16-bit WAV**, and streams 1024-frame `Int16MultiArray` chunks to `/miro/control/stream` with pacing to avoid buffer overflow.

## Repository Layout

- `src/main.py` — Main `MiroBrain` ROS node and state machine
- `src/yolo_detector.py` — YOLOv8 person detector and tracker wrapper
- `src/user_recognition.py` — InsightFace reference embedding and matching logic
- `src/miro_controller.py` — Angular alignment and sonar distance stop controller
- `src/audio_handler.py` — TTS synthesis, WAV resampling, and chunked buffer reader
- `docs/` — Network setup, webcam testing, and ROS configuration notes

## Setup & Usage

### Prerequisites
- ROS environment with `rospy`, `sensor_msgs`, `geometry_msgs`, and `std_msgs`
- Python `3.8.12` (e.g., via `pyenv` / `.venv`)
- System tools such as `ffmpeg` (for `pydub`) and `cmake` (if building `dlib`)

### Install Dependencies
```bash
git clone [https://github.com/BehavingSundew/MIRO-E.git](https://github.com/BehavingSundew/MIRO-E.git)
cd MIRO-E
pip install -r requirements.txt
