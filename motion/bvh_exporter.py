"""記録した姿勢ランドマークをBVH形式の骨格モーションに変換します。"""

from pathlib import Path
import math

# Standard BVH hierarchy with a compact humanoid skeleton. Rotations are estimated
# from observed 2D/3D segment directions; root translation is camera-relative.
# BVHに出力する骨格階層。各関節のオフセットと出力チャンネルを定義します。
JOINTS = [
 ('Hips',None,(0,0,0),('Xposition','Yposition','Zposition','Zrotation','Xrotation','Yrotation')),
 ('Spine','Hips',(0,12,0),('Zrotation','Xrotation','Yrotation')),
 ('Chest','Spine',(0,18,0),('Zrotation','Xrotation','Yrotation')),
 ('Neck','Chest',(0,16,0),('Zrotation','Xrotation','Yrotation')),
 ('Head','Neck',(0,10,0),('Zrotation','Xrotation','Yrotation')),
 ('LeftShoulder','Chest',(-9,13,0),('Zrotation','Xrotation','Yrotation')),
 ('LeftArm','LeftShoulder',(-12,0,0),('Zrotation','Xrotation','Yrotation')),
 ('LeftForeArm','LeftArm',(-25,0,0),('Zrotation','Xrotation','Yrotation')),
 ('LeftHand','LeftForeArm',(-23,0,0),('Zrotation','Xrotation','Yrotation')),
 ('RightShoulder','Chest',(9,13,0),('Zrotation','Xrotation','Yrotation')),
 ('RightArm','RightShoulder',(12,0,0),('Zrotation','Xrotation','Yrotation')),
 ('RightForeArm','RightArm',(25,0,0),('Zrotation','Xrotation','Yrotation')),
 ('RightHand','RightForeArm',(23,0,0),('Zrotation','Xrotation','Yrotation')),
 ('LeftUpLeg','Hips',(-9,-4,0),('Zrotation','Xrotation','Yrotation')),
 ('LeftLeg','LeftUpLeg',(0,-38,0),('Zrotation','Xrotation','Yrotation')),
 ('LeftFoot','LeftLeg',(0,-38,8),('Zrotation','Xrotation','Yrotation')),
 ('RightUpLeg','Hips',(9,-4,0),('Zrotation','Xrotation','Yrotation')),
 ('RightLeg','RightUpLeg',(0,-38,0),('Zrotation','Xrotation','Yrotation')),
 ('RightFoot','RightLeg',(0,-38,8),('Zrotation','Xrotation','Yrotation')),
]
CHILDREN={p:[] for _,p,_,_ in JOINTS if p}
for name,parent,_,_ in JOINTS:
    if parent: CHILDREN[parent].append(name)

# Each BVH joint is driven by a corresponding MediaPipe body segment.
# Midpoints are represented as tuples of landmark indices.
# MediaPipeのランドマーク番号とBVH関節の対応関係です。
SEGMENTS={
 'Spine':((23,24),(11,12)), 'Chest':((23,24),(11,12)), 'Neck':((11,12),(7,8)),
 'Head':((7,8),(0,)),
 'LeftShoulder':((11,12),(11,)), 'LeftArm':((11,),(13,)), 'LeftForeArm':((13,),(15,)),
 'LeftHand':((15,),(17,19)), 'RightShoulder':((11,12),(12,)), 'RightArm':((12,),(14,)),
 'RightForeArm':((14,),(16,)), 'RightHand':((16,),(18,20)),
 'LeftUpLeg':((23,),(25,)), 'LeftLeg':((25,),(27,)), 'LeftFoot':((27,),(31,)),
 'RightUpLeg':((24,),(26,)), 'RightLeg':((26,),(28,)), 'RightFoot':((28,),(32,))}

# 指定されたランドマーク群の平均位置を求め、関節間の代表点にします。
def _landmark(pose, indices):
    if not indices or max(indices)>=len(pose): return None
    pts=[pose[i] for i in indices]
    return tuple(sum(float(p[k]) for p in pts)/len(pts) for k in range(3))

def _wrap_degrees(value):
    return (value+180.0)%360.0-180.0

# 観測した関節方向と基準方向との差からBVH用の回転角を推定します。
def _rotation(name, pose):
    if not pose or len(pose)<33 or name not in SEGMENTS: return (0.0,0.0,0.0)
    a,b=SEGMENTS[name]; p=_landmark(pose,a); q=_landmark(pose,b)
    if p is None or q is None: return (0.0,0.0,0.0)
    dx=q[0]-p[0]; dy=-(q[1]-p[1]); dz=-(q[2]-p[2])
    length=math.sqrt(dx*dx+dy*dy+dz*dz)
    if length<1e-5: return (0.0,0.0,0.0)
    # BVH offsets define the neutral direction. Export only the delta from that direction.
    child_names=CHILDREN.get(name,[])
    child=next((item for item in JOINTS if child_names and item[0]==child_names[0]),None)
    rest=(child[2] if child else (0,5,0))
    target_angle=math.degrees(math.atan2(dy,dx))
    rest_angle=math.degrees(math.atan2(rest[1],rest[0]))
    rz=_wrap_degrees(target_angle-rest_angle)
    rx=math.degrees(math.atan2(dz,math.hypot(dx,dy)))
    return (rz,rx,0.0)

# 骨格階層・フレーム時間・各フレームの関節値をBVHテキストとして書き出します。
def export_bvh(frames, path, frame_time=None):
    if not frames: raise ValueError('BVHに出力するフレームがありません')
    if frame_time is None:
        ts=[float(f.get('timestamp',i/15)) for i,f in enumerate(frames)]
        diffs=[b-a for a,b in zip(ts,ts[1:]) if b>a]
        frame_time=sum(diffs)/len(diffs) if diffs else 1/15
    lines=['HIERARCHY']
    def emit(name, depth):
        item=next(x for x in JOINTS if x[0]==name); _,_,off,ch=item; pad='  '*depth
        lines.append(f'{pad}ROOT {name}' if name=='Hips' else f'{pad}JOINT {name}')
        lines.append(pad+'{'); lines.append(pad+f'  OFFSET {off[0]} {off[1]} {off[2]}')
        lines.append(pad+f'  CHANNELS {len(ch)} '+ ' '.join(ch))
        for child in CHILDREN.get(name,[]): emit(child,depth+1)
        if not CHILDREN.get(name):
            lines.extend([pad+'  End Site',pad+'  {',pad+'    OFFSET 0 5 0',pad+'  }'])
        lines.append(pad+'}')
    emit('Hips',0)
    channels=[]
    for name,_,_,ch in JOINTS: channels.extend((name,c) for c in ch)
    lines += ['MOTION',f'Frames: {len(frames)}',f'Frame Time: {frame_time:.8f}']
    for frame in frames:
        pose=(frame.get('pose') or {}).get('landmarks') or []
        values=[]
        for name,_,_,ch in JOINTS:
            if name=='Hips':
                if len(pose)>24:
                    hipx=(pose[23][0]+pose[24][0])/2; hipy=(pose[23][1]+pose[24][1])/2
                    root=(0.0,(0.5-hipy)*100.0,(0.5-hipx)*30.0)
                else: root=(0.0,0.0,0.0)
                rot=(0.0,0.0,0.0)
            else: root=(0.0,0.0,0.0); rot=_rotation(name,pose)
            for c in ch:
                values.append({'Xposition':root[0],'Yposition':root[1],'Zposition':root[2],
                  'Zrotation':rot[0],'Xrotation':rot[1],'Yrotation':rot[2]}[c])
        lines.append(' '.join(f'{v:.5f}' for v in values))
    Path(path).write_text('\n'.join(lines)+'\n',encoding='utf-8')
