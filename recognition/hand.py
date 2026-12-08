"""MediaPipe Hand Landmarkerによる左右の手・指のランドマーク推定を行います。"""

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# 左右最大2本の手を認識し、各手の21点ランドマークを取得します。
class HandRecognizer:
    def __init__(self, model_path, confidence=0.45):
        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO, num_hands=2,
            min_hand_detection_confidence=confidence,
            min_hand_presence_confidence=confidence,
            min_tracking_confidence=confidence)
        self.task = vision.HandLandmarker.create_from_options(options)

    # 手のランドマークを左右の識別名と対応付けて返します。
    def process(self, bgr, timestamp_ms):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        result = self.task.detect_for_video(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), int(timestamp_ms))
        hands = {}
        if not result.hand_landmarks: return hands
        for i, points in enumerate(result.hand_landmarks):
            side = 'Right'
            if result.handedness and result.handedness[i]:
                side = result.handedness[i][0].category_name
            hands[side.lower()] = [[float(pt.x), float(pt.y), float(pt.z)] for pt in points]
        return hands

    def close(self): self.task.close()
