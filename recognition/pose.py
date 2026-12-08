"""MediaPipe Pose Landmarkerによる全身姿勢とワールド座標の推定を行います。"""

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# MediaPipe Pose Landmarkerを初期化し、全身33点の姿勢を推定します。
class PoseRecognizer:
    def __init__(self, model_path, confidence=0.5):
        options = vision.PoseLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO, num_poses=1,
            min_pose_detection_confidence=confidence,
            min_pose_presence_confidence=confidence,
            min_tracking_confidence=confidence)
        self.task = vision.PoseLandmarker.create_from_options(options)

    # OpenCVのBGR画像をMediaPipe用RGBに変換し、動画モードで姿勢推定します。
    def process(self, bgr, timestamp_ms):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        result = self.task.detect_for_video(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), int(timestamp_ms))
        if not result.pose_landmarks: return None
        pts = result.pose_landmarks[0]
        world = result.pose_world_landmarks[0] if result.pose_world_landmarks else pts
        return {
            'landmarks': [[float(p.x), float(p.y), float(p.z), float(p.visibility)] for p in pts],
            'world_landmarks': [[float(p.x), float(p.y), float(p.z), float(p.visibility)] for p in world]
        }
    def close(self): self.task.close()
