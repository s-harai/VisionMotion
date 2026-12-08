"""認識結果を時刻付きフレームとして蓄積する記録クラスです。"""

import time

# カメラ認識ループから受け取った結果を、記録開始からの経過時間とともに保存します。
class MotionRecorder:
    def __init__(self): self.frames=[]; self.started=None; self.recording=False
    def start(self): self.frames=[]; self.started=time.perf_counter(); self.recording=True
    def add(self, pose, face, fps=15, hands=None):
        if not self.recording: return
        now=time.perf_counter()
        self.frames.append({'timestamp': now-self.started, 'pose':pose, 'face':face, 'hands':hands or {}, 'fps':fps})
    def stop(self): self.recording=False; return list(self.frames)
