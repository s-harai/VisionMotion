"""連続するランドマーク座標の揺れを抑える平滑化処理を提供します。"""

import numpy as np

# 現在値と前回値を混ぜ、フレーム間の細かな位置の揺れを抑えます。
class LandmarkSmoother:
    def __init__(self, alpha=0.55): self.alpha, self.previous = alpha, None
    def apply(self, values):
        x = np.asarray(values, dtype=np.float32)
        if self.previous is None or self.previous.shape != x.shape: out = x
        else: out = self.alpha*x + (1-self.alpha)*self.previous
        self.previous = out.copy(); return out
    def reset(self): self.previous = None
