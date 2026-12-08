"""Vision MotionのWebアプリ本体。カメラ入力・認識・記録・再生APIをまとめます。"""

import asyncio, base64, json, threading, time, webbrowser, shutil
from datetime import datetime
from pathlib import Path
from contextlib import asynccontextmanager
import cv2, uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from config import *
from capture.source_manager import SourceManager
from recognition.pose import PoseRecognizer
from recognition.face import FaceRecognizer
from recognition.hand import HandRecognizer
from recognition.smoothing import LandmarkSmoother
from motion.recorder import MotionRecorder
from motion.json_exporter import save_json,load_json
from motion.bvh_exporter import export_bvh

# アプリ全体で共有する状態。認識器、入力元、最新フレーム、記録・再生状態を保持します。
class AppState:
 def __init__(self):
  self.sources=SourceManager(); self.pose=None; self.face=None; self.hand=None; self.smoother=LandmarkSmoother(SMOOTHING_ALPHA)
  self.recorder=MotionRecorder(); self.latest={'status':'待機中','pose':None,'face':None,'hands':{},'preview':None}
  self.clients=set(); self.lock=threading.Lock(); self.worker=None; self.stop_event=threading.Event(); self.play_thread=None; self.play_stop=threading.Event()
  self.world_smoother=LandmarkSmoother(SMOOTHING_ALPHA)
 # 初回のカメラ起動時に認識モデルを読み込み、以降は同じインスタンスを再利用します。
 def start_models(self):
  if not POSE_MODEL.exists() or not FACE_MODEL.exists() or not HAND_MODEL.exists(): raise RuntimeError('認識モデルがありません。python download_models.py を実行してください')
  if self.pose is None: self.pose=PoseRecognizer(POSE_MODEL,POSE_CONFIDENCE)
  if self.face is None: self.face=FaceRecognizer(FACE_MODEL,FACE_CONFIDENCE)
  if self.hand is None: self.hand=HandRecognizer(HAND_MODEL)
 # カメラ入力を開始し、別スレッドでフレーム取得と認識を実行します。
 def start_source(self):
  self.play_stop.set(); self.stop_source(); self.start_models()
  self.sources.open_camera(CAMERA_INDEX)
  self.smoother.reset(); self.world_smoother.reset(); self.stop_event.clear()
  self.worker=threading.Thread(target=self._capture_loop,daemon=True); self.worker.start()
 def stop_source(self):
  self.stop_event.set()
  if self.worker and self.worker.is_alive(): self.worker.join(timeout=2)
  self.sources.close()
  with self.lock: self.latest.update({'status':'待機中','pose':None,'face':None,'hands':{},'preview':None})
 # カメラ画像を一定間隔で取得し、姿勢・顔・手の推定とプレビュー生成を行います。
 def _capture_loop(self):
  interval=1/TARGET_FPS
  while not self.stop_event.is_set():
   start=time.perf_counter()
   try:
    frame=self.sources.read()
    if frame is None: time.sleep(.02); continue
    h,w=frame.shape[:2]; scale=min(1,MAX_FRAME_DIMENSION/max(h,w))
    if scale<1: frame=cv2.resize(frame,(int(w*scale),int(h*scale)))
    frame_timestamp_ms=int(time.monotonic()*1000)
    pose=self.pose.process(frame, frame_timestamp_ms); face=self.face.process(frame, frame_timestamp_ms); hands=self.hand.process(frame, frame_timestamp_ms)
    if self.stop_event.is_set(): break
    if pose:
     arr=self.smoother.apply([p[:3] for p in pose['landmarks']])
     pose['landmarks']=[[float(arr[i][0]),float(arr[i][1]),float(arr[i][2]),pose['landmarks'][i][3]] for i in range(len(arr))]
     if pose.get('world_landmarks'):
      world_arr=self.world_smoother.apply([p[:3] for p in pose['world_landmarks']])
      pose['world_landmarks']=[[float(world_arr[i][0]),float(world_arr[i][1]),float(world_arr[i][2]),pose['world_landmarks'][i][3]] for i in range(len(world_arr))]
    preview=cv2.resize(frame,(320,int(frame.shape[0]*320/frame.shape[1])))
    self.draw_skeleton(preview, pose, face, hands)
    ok,buf=cv2.imencode('.jpg',preview,[cv2.IMWRITE_JPEG_QUALITY,55])
    with self.lock:
     if self.stop_event.is_set(): break
     self.latest={'status':'人体認識中' if pose else '人物未検出','pose':pose,'face':face,'hands':hands,
      'preview':base64.b64encode(buf).decode() if ok else None}
     if self.recorder.recording: self.recorder.add(pose,face,TARGET_FPS,hands)
   except Exception as exc:
    with self.lock: self.latest.update({'status':f'処理エラー: {exc}'})
   time.sleep(max(0,interval-(time.perf_counter()-start)))
 # 認識したランドマークをカメラプレビュー上に線と点で重ねて表示します。
 def draw_skeleton(self, image, pose, face, hands):
  h,w=image.shape[:2]; green=(40,255,90); thick=2
  pose_edges=[(0,1),(1,2),(2,3),(3,7),(0,4),(4,5),(5,6),(6,8),
   (9,10),(11,12),(11,13),(13,15),(15,17),(15,19),(15,21),(17,19),
   (12,14),(14,16),(16,18),(16,20),(16,22),(18,20),(11,23),(12,24),(23,24),
   (23,25),(25,27),(27,29),(29,31),(27,31),(24,26),(26,28),(28,30),(30,32),(28,32)]
  def xy(pt): return (int(max(0,min(w-1,pt[0]*w))),int(max(0,min(h-1,pt[1]*h))))
  if pose and pose.get('landmarks'):
   pts=pose['landmarks']
   for a,b in pose_edges:
    if a<len(pts) and b<len(pts) and pts[a][3]>.25 and pts[b][3]>.25:
     cv2.line(image,xy(pts[a]),xy(pts[b]),green,thick,cv2.LINE_AA)
   for pt in pts:
    if pt[3]>.25: cv2.circle(image,xy(pt),3,green,-1,cv2.LINE_AA)
  if face and face.get('landmarks'):
   pts=face['landmarks']
   # Facial oval, eyebrows, eyes and lips (MediaPipe Face Landmarker indices).
   contours=[[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109,10],
    [70,63,105,66,107,55,65,52,53,46,70],[300,293,334,296,336,285,295,282,283,276,300],
    [33,160,158,133,153,144,163,7,33],[362,385,387,263,373,380,390,249,362],
    [61,146,91,181,84,17,314,405,321,375,291]]
   for line in contours:
    for a,b in zip(line,line[1:]):
     if max(a,b)<len(pts): cv2.line(image,xy(pts[a]),xy(pts[b]),green,1,cv2.LINE_AA)
  hand_edges=[(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),(13,17),(17,18),(18,19),(19,20),(0,17)]
  for points in (hands or {}).values():
   for a,b in hand_edges:
    if max(a,b)<len(points): cv2.line(image,xy(points[a]),xy(points[b]),green,2,cv2.LINE_AA)
   for pt in points: cv2.circle(image,xy(pt),2,green,-1,cv2.LINE_AA)


# FastAPIの各エンドポイントから利用するアプリ状態を生成します。
state=AppState()
@asynccontextmanager
async def lifespan(app):
 yield
 state.stop_source()
 if state.pose: state.pose.close()
 if state.face: state.face.close()
 if state.hand: state.hand.close()
app=FastAPI(title='Vision Motion',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=ROOT/'ui'),name='static')
# Web画面と、カメラ・記録・再生を操作するAPIを提供します。
@app.get('/')
def home(): return FileResponse(ROOT/'ui'/'index.html')
@app.get('/api/status')
def status():
 with state.lock: return {k:v for k,v in state.latest.items() if k!='preview'}
@app.post('/api/camera')
def camera():
 try: state.start_source(); return {'ok':True,'source':'camera'}
 except Exception as e: raise HTTPException(400,str(e))
@app.post('/api/stop')
def stop(): state.stop_source(); return {'ok':True}
@app.post('/api/record/start')
def record_start(): state.recorder.start(); return {'ok':True}
# 記録を終了し、日時別フォルダーにJSONとBVHをまとめて保存します。
@app.post('/api/record/stop')
def record_stop():
 frames=state.recorder.stop()
 if not frames: raise HTTPException(400,'記録データがありません')
 RECORDING_DIR.mkdir(parents=True,exist_ok=True)
 stamp=datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
 folder=RECORDING_DIR/stamp
 suffix=1
 while folder.exists():
  folder=RECORDING_DIR/f'{stamp}_{suffix:02d}'; suffix+=1
 folder.mkdir(parents=True,exist_ok=False)
 jp=folder/'motion.json'; bp=folder/'motion.bvh'
 metadata={'application':'Vision Motion','pose_model':'MediaPipe Pose Landmarker Lite','face_model':'MediaPipe Face Landmarker','fps_target':TARGET_FPS,'recorded_at_local':datetime.now().astimezone().isoformat()}
 try:
  save_json(frames,jp,metadata); export_bvh(frames,bp)
 except Exception:
  shutil.rmtree(folder,ignore_errors=True)
  raise
 return {'ok':True,'frames':len(frames),'folder':str(folder.relative_to(ROOT)),'json':str(jp.relative_to(ROOT)),'bvh':str(bp.relative_to(ROOT))}
class LoadRequest(BaseModel): filename:str
# 保存済みJSONを読み込み、記録時のタイミングに合わせて再生します。
@app.post('/api/motion/load')
def motion_load(req:LoadRequest):
 path=(RECORDING_DIR/req.filename).resolve()
 if not path.is_relative_to(RECORDING_DIR.resolve()) or path.suffix.lower()!='.json' or not path.is_file(): raise HTTPException(400,'録画JSONが見つかりません')
 try: data=load_json(path)
 except Exception as e: raise HTTPException(400,str(e))
 state.play_stop.set(); state.stop_source()
 def playback():
  state.play_stop.clear(); start=time.perf_counter(); frames=data['frames']; base=frames[0].get('timestamp',0)
  for f in frames:
   if state.play_stop.is_set(): break
   target=float(f.get('timestamp',base))-base
   delay=target-(time.perf_counter()-start)
   if delay>0 and state.play_stop.wait(delay): break
   with state.lock: state.latest.update({'status':'モーション再生中','pose':f.get('pose'),'face':f.get('face'),'hands':f.get('hands',{})})
 state.play_thread=threading.Thread(target=playback,daemon=True); state.play_thread.start()
 return {'ok':True,'frames':len(data['frames'])}
@app.post('/api/play/stop')
def play_stop(): state.play_stop.set(); return {'ok':True}
@app.get('/api/recordings')
def recordings():
 files=[p for p in RECORDING_DIR.rglob('*.json') if p.name=='motion.json' or p.name.startswith('motion_')]
 return {'files':[p.relative_to(RECORDING_DIR).as_posix() for p in sorted(files,reverse=True)]}


# WebSocketで最新の認識結果をブラウザーへ定期送信します。
@app.websocket('/ws')
async def websocket(ws:WebSocket):
 await ws.accept(); state.clients.add(ws)
 try:
  while True:
   with state.lock: payload=dict(state.latest)
   await ws.send_text(json.dumps(payload,ensure_ascii=False))
   await asyncio.sleep(1/15)
 except WebSocketDisconnect: pass
 finally: state.clients.discard(ws)

# Pythonから直接起動した場合にローカルWebサーバーを立ち上げます。
if __name__=='__main__':
 print('Vision Motion: http://127.0.0.1:8765')
 threading.Timer(1.2,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
 uvicorn.run(app,host=HOST,port=PORT,log_level='warning')
