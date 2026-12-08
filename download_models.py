"""MediaPipeで使用する姿勢・顔・手の認識モデルをダウンロードします。"""

from pathlib import Path
from urllib.request import urlretrieve
from config import MODEL_DIR,POSE_MODEL,FACE_MODEL,HAND_MODEL

# MediaPipe公式配布元から取得するモデルファイルと保存先の対応表です。
MODELS={
 POSE_MODEL:'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task',
 FACE_MODEL:'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task',
 HAND_MODEL:'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
}
# 既に正常なモデルがある場合は再取得せず、不足分だけダウンロードします。
def main():
 MODEL_DIR.mkdir(exist_ok=True)
 for path,url in MODELS.items():
  if path.exists() and path.stat().st_size>100_000: print(f'OK: {path.name}'); continue
  print(f'Downloading {path.name} ...'); urlretrieve(url,path)
  if path.stat().st_size<100_000: raise RuntimeError(f'モデルファイルが不正です: {path}')
 print('モデル準備完了')
if __name__=='__main__': main()
