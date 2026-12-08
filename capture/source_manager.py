"""映像入力元の開始・取得・終了をまとめて管理します。"""

from .camera import CameraSource

# 現在使用している入力元を保持し、開始・読み込み・終了を仲介します。
class SourceManager:
    def __init__(self): self.source = None
    def open_camera(self, index=0):
        self.close(); self.source = CameraSource(index).start(); return 'camera'
    def read(self): return self.source.read() if self.source else None
    def close(self):
        if self.source: self.source.close(); self.source = None
