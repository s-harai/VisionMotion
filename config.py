"""アプリ全体で共有するパス、カメラ設定、認識パラメーターを定義します。"""

from pathlib import Path

# プロジェクトの場所を基準に、モデルや記録データの保存先を組み立てます。
ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models"
RECORDING_DIR = ROOT / "recordings"
POSE_MODEL = MODEL_DIR / "pose_landmarker_lite.task"
FACE_MODEL = MODEL_DIR / "face_landmarker.task"
HAND_MODEL = MODEL_DIR / "hand_landmarker.task"
# ローカルPC内だけで利用するサーバーと、カメラ・認識処理の設定です。
HOST = "127.0.0.1"
PORT = 8765
CAMERA_INDEX = 0
CAPTURE_WIDTH = 640
CAPTURE_HEIGHT = 480
TARGET_FPS = 15
POSE_CONFIDENCE = 0.5
FACE_CONFIDENCE = 0.5
SMOOTHING_ALPHA = 0.55
MAX_FRAME_DIMENSION = 640
