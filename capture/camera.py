"""OpenCVを使ってWebカメラを起動し、映像フレームを取得します。"""

import cv2

# OpenCVのVideoCaptureを包み、カメラ操作を一か所にまとめます。
class CameraSource:
    def __init__(self, index=0, width=640, height=480):
        self.index, self.width, self.height = index, width, height
        self.cap = None

    # DirectShowを指定してWindowsのカメラを開き、希望する解像度を設定します。
    def start(self):
        self.cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        if not self.cap.isOpened():
            self.cap.release(); self.cap = None
            raise RuntimeError(f"Webカメラ {self.index} を開けません")
        return self

    # 1フレーム取得し、左右反転して鏡のようなプレビューにします。
    def read(self):
        if self.cap is None: return None
        ok, frame = self.cap.read()
        return cv2.flip(frame, 1) if ok else None

    def close(self):
        if self.cap is not None:
            self.cap.release(); self.cap = None
