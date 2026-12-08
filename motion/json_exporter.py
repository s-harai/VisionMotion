"""モーションデータをVision Motion独自のJSON形式で保存・読み込みします。"""

import json
from datetime import datetime, timezone
from pathlib import Path

# フレームと記録条件を、後から再生できるJSONファイルとして保存します。
def save_json(frames, path, metadata=None):
    payload={'format':'VisionMotion-JSON-1.0','created_utc':datetime.now(timezone.utc).isoformat(),
      'coordinate_system':{'image':'x right, y down, z depth; normalized 0..1','world':'MediaPipe pose-world coordinates, meters, camera-relative'},
      'metadata':metadata or {},'frame_count':len(frames),'frames':frames}
    Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    return payload

# JSONを読み込み、Vision Motion形式かどうかを確認して返します。
def load_json(path):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    if data.get('format')!='VisionMotion-JSON-1.0' or not isinstance(data.get('frames'),list):
        raise ValueError('Vision Motion JSON形式ではありません')
    return data
