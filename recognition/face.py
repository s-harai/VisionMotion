"""MediaPipe Face Landmarkerによる顔ランドマーク・表情推定を行います。"""

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# 顔の位置だけでなく、表情ブレンドシェイプも取得する認識器です。
class FaceRecognizer:
    def __init__(self, model_path, confidence=0.5):
        options = vision.FaceLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO, num_faces=1,
            min_face_detection_confidence=confidence,
            min_face_presence_confidence=confidence,
            min_tracking_confidence=confidence,
            output_face_blendshapes=True, output_facial_transformation_matrixes=True)
        self.task = vision.FaceLandmarker.create_from_options(options)
    # 顔ランドマーク、表情値、顔の変換行列を取得してJSON化しやすい形にします。
    def process(self, bgr, timestamp_ms):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        result = self.task.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), int(timestamp_ms))
        if not result.face_landmarks: return None
        blend = {}
        if result.face_blendshapes:
            blend = {c.category_name: float(c.score) for c in result.face_blendshapes[0]}
        matrix = None
        if result.facial_transformation_matrixes:
            matrix = result.facial_transformation_matrixes[0].tolist()
        return {'blendshapes': blend, 'transformation_matrix': matrix,
                'landmarks': [[float(p.x), float(p.y), float(p.z)] for p in result.face_landmarks[0]]}
    def close(self): self.task.close()
