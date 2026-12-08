import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
const $=id=>document.getElementById(id); const message=t=>$('message').textContent=t;
// 3Dシーン、カメラ、描画領域を初期化します。
const scene=new THREE.Scene(); scene.background=new THREE.Color(0x111722);
const camera=new THREE.PerspectiveCamera(30,1,.1,100); camera.position.set(0,1.35,3.2);
const renderer=new THREE.WebGLRenderer({antialias:true,alpha:false}); renderer.setPixelRatio(Math.min(devicePixelRatio,1.5)); renderer.outputColorSpace=THREE.SRGBColorSpace; $('avatar').appendChild(renderer.domElement);
// OrbitControlsのイベント対象を描画Canvasに限定し、右上の操作ボタンとの干渉を防ぎます。
const controls=new OrbitControls(camera, renderer.domElement); controls.enableDamping=true; controls.dampingFactor=.08; controls.enablePan=true; controls.minDistance=.65; controls.maxDistance=12; controls.target.set(0,1,0);
scene.add(new THREE.HemisphereLight(0xffffff,0x687080,2)); const key=new THREE.DirectionalLight(0xffffff,2.1);key.position.set(1,2,3);scene.add(key);
const grid=new THREE.GridHelper(4,12,0x34445c,0x263348);grid.position.y=-.02;scene.add(grid);
// 表示欄のサイズに合わせてカメラ比率とWebGL描画サイズを更新します。
function resize(){const w=$('avatar').clientWidth,h=$('avatar').clientHeight;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false)}new ResizeObserver(resize).observe($('avatar'));resize();
let vrm=null,frameCount=0,lastFps=performance.now(),retargetBones=new Map();
// VRM全体の境界から中心と大きさを求め、全身が画面内に収まる距離へ調整します。
function frameAvatar(){
 if(!vrm)return;
 vrm.scene.updateMatrixWorld(true);
 const bounds=new THREE.Box3().setFromObject(vrm.scene);
 if(bounds.isEmpty())return;
 const sphere=bounds.getBoundingSphere(new THREE.Sphere());
 const center=sphere.center;
 const radius=Math.max(sphere.radius,0.25);
 controls.target.copy(center);
 // Fit the complete model in both portrait and landscape viewer sizes.
 const vFov=THREE.MathUtils.degToRad(camera.fov);
 const hFov=2*Math.atan(Math.tan(vFov/2)*Math.max(camera.aspect,0.01));
 const limitingFov=Math.min(vFov,hFov);
 const distance=(radius/Math.sin(limitingFov/2))*1.15;
 camera.position.set(center.x,center.y,center.z+distance);
 controls.minDistance=Math.max(0.05,radius*0.15);
 controls.maxDistance=Math.max(20,radius*30);
 camera.near=Math.max(0.01,radius/100); camera.far=Math.max(100,radius*100);
 camera.updateProjectionMatrix();
 controls.update();
}
// カメラと注視点の距離を倍率で変更し、現在の向き・角度は維持します。
function zoomAvatar(factor){
 if(!vrm)return;
 const offset=camera.position.clone().sub(controls.target);
 const distance=THREE.MathUtils.clamp(offset.length()*factor,controls.minDistance,controls.maxDistance);
 if(offset.lengthSq()<1e-8)offset.set(0,0,1);
 offset.setLength(distance);
 camera.position.copy(controls.target).add(offset);
 controls.update();
}
// 右上のボタン操作。OrbitControlsはCanvasだけを監視するためクリックと干渉しません。
$('zoomIn').addEventListener('click',e=>{e.stopPropagation();zoomAvatar(0.8)});
$('zoomOut').addEventListener('click',e=>{e.stopPropagation();zoomAvatar(1.25)});
$('viewReset').addEventListener('click',e=>{e.stopPropagation();frameAvatar()});
const loader=new GLTFLoader();loader.register(parser=>new VRMLoaderPlugin(parser));
// 選択されたVRMを読み込み、以前のモデルを破棄してからシーンへ追加します。
$('vrmFile').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;try{const url=URL.createObjectURL(file);const gltf=await loader.loadAsync(url);if(vrm){scene.remove(vrm.scene);VRMUtils.deepDispose(vrm.scene)}vrm=gltf.userData.vrm;scene.add(vrm.scene);if(vrm.meta?.metaVersion==='0') VRMUtils.rotateVRM0(vrm);vrm.scene.updateMatrixWorld(true);cacheRestBones();frameAvatar();$('empty').style.display='none';$('vrmStatus').textContent=`読み込み済み: ${file.name}`;message('VRMを読み込みました。入力を開始してください。');URL.revokeObjectURL(url)}catch(err){message('VRM読み込み失敗: '+err.message)}});
// Retargeting uses each VRM model's actual rest pose instead of assuming every
// bone points along a fixed global axis. This avoids overwriting the model's bind pose.
// MediaPipeの身体ランドマークをVRM Humanoidの各ボーンへ対応付けます。
const boneSpecs=[
 {name:'spine',child:'chest',from:[23,24],to:[11,12]},
 {name:'chest',child:'neck',from:[23,24],to:[11,12]},
 {name:'neck',child:'head',from:[11,12],to:[7,8]},
 {name:'leftShoulder',child:'leftUpperArm',from:[11,12],to:[11]},
 {name:'leftUpperArm',child:'leftLowerArm',from:[11],to:[13]},
 {name:'leftLowerArm',child:'leftHand',from:[13],to:[15]},
 {name:'leftHand',child:'leftIndexProximal',from:[15],to:[17,19]},
 {name:'rightShoulder',child:'rightUpperArm',from:[11,12],to:[12]},
 {name:'rightUpperArm',child:'rightLowerArm',from:[12],to:[14]},
 {name:'rightLowerArm',child:'rightHand',from:[14],to:[16]},
 {name:'rightHand',child:'rightIndexProximal',from:[16],to:[18,20]},
 {name:'leftUpperLeg',child:'leftLowerLeg',from:[23],to:[25]},
 {name:'leftLowerLeg',child:'leftFoot',from:[25],to:[27]},
 {name:'leftFoot',child:'leftToes',from:[27],to:[31]},
 {name:'rightUpperLeg',child:'rightLowerLeg',from:[24],to:[26]},
 {name:'rightLowerLeg',child:'rightFoot',from:[26],to:[28]},
 {name:'rightFoot',child:'rightToes',from:[28],to:[32]}
];
const tmpDir=new THREE.Vector3();
const deltaQ=new THREE.Quaternion(),desiredWorldQ=new THREE.Quaternion(),parentWorldQ=new THREE.Quaternion(),localQ=new THREE.Quaternion();
const fingerSpecs=[];
for(const side of ['left','right']){
 const mpSide=side==='left'?'left':'right';
 const fingers=[['Thumb',1,2,3],['Index',5,6,7],['Middle',9,10,11],['Ring',13,14,15],['Little',17,18,19]];
 for(const [finger,a,b,c] of fingers){
  const base=finger==='Thumb'?'Metacarpal':'Proximal';
  const mid=finger==='Thumb'?'Proximal':'Intermediate';
  fingerSpecs.push({key:`${side}${finger}${base}`,side,from:a,to:b});
  fingerSpecs.push({key:`${side}${finger}${mid}`,side,from:b,to:c});
 }
}
// モデル固有の初期ボーン方向を保存し、姿勢反映時の基準として使用します。
function cacheRestBones(){
 retargetBones.clear();if(!vrm?.humanoid)return;vrm.scene.updateMatrixWorld(true);
 for(const spec of boneSpecs){
  const bone=vrm.humanoid.getNormalizedBoneNode(spec.name);
  const child=vrm.humanoid.getNormalizedBoneNode(spec.child);
  if(!bone||!child||!bone.parent)continue;
  const a=bone.getWorldPosition(new THREE.Vector3());
  const b=child.getWorldPosition(new THREE.Vector3());
  const direction=b.sub(a);if(direction.length()<1e-5)continue;direction.normalize();
  retargetBones.set(spec.name,{bone,restDirection:direction,restWorldQuaternion:bone.getWorldQuaternion(new THREE.Quaternion()),spec});
 }
 for(const spec of fingerSpecs){
  const bone=vrm.humanoid.getNormalizedBoneNode(spec.key);
  const childName=spec.key.replace(/(Metacarpal|Proximal|Intermediate)$/,(m)=>m==='Metacarpal'?'Proximal':m==='Proximal'?'Intermediate':'Distal');
  const child=vrm.humanoid.getNormalizedBoneNode(childName);
  if(!bone||!child||!bone.parent)continue;
  const a=bone.getWorldPosition(new THREE.Vector3()),b=child.getWorldPosition(new THREE.Vector3());
  const direction=b.sub(a);if(direction.length()<1e-5)continue;direction.normalize();
  retargetBones.set(spec.key,{bone,restDirection:direction,restWorldQuaternion:bone.getWorldQuaternion(new THREE.Quaternion()),spec});
 }
}
// 画像座標とワールド座標を組み合わせ、ボーン方向計算用の3D点を作ります。
function landmarkPoint(pose,indices){
 const pts=indices.map(i=>pose?.landmarks?.[i]).filter(p=>p && (p[3]===undefined || p[3]>=.25));
 if(!pts.length)return null;
 let x=0,y=0;for(const p of pts){x+=p[0];y+=p[1]}x/=pts.length;y/=pts.length;
 const world=pose.world_landmarks||[];
 let z=0;
 if(world.length>32){
  const hipZ=((world[23]?.[2]||0)+(world[24]?.[2]||0))*.5;
  const sw=Math.hypot((world[11]?.[0]||0)-(world[12]?.[0]||0),(world[11]?.[1]||0)-(world[12]?.[1]||0),(world[11]?.[2]||0)-(world[12]?.[2]||0))||.25;
  const imageSw=Math.abs((pose.landmarks[11]?.[0]||.5)-(pose.landmarks[12]?.[0]||.5))*2||.3;
  const pointZ=indices.reduce((sum,i)=>sum+(world[i]?.[2]||0),0)/indices.length;
  z=-(pointZ-hipZ)/sw*imageSw;
 }else{z=-(pts.reduce((sum,p)=>sum+(p[2]||0),0)/pts.length)*2}
 return new THREE.Vector3((x-.5)*2,(.5-y)*2,z);
}
// 対応する身体の方向に合わせて、VRMボーンの回転を滑らかに補間します。
function applyBoneDirection(name,pose){
 const entry=retargetBones.get(name);if(!entry)return;
 const from=landmarkPoint(pose,entry.spec.from),to=landmarkPoint(pose,entry.spec.to);
 if(!from||!to)return;tmpDir.subVectors(to,from);if(tmpDir.length()<.025)return;tmpDir.normalize();
 deltaQ.setFromUnitVectors(entry.restDirection,tmpDir);
 desiredWorldQ.copy(deltaQ).multiply(entry.restWorldQuaternion);
 entry.bone.parent.getWorldQuaternion(parentWorldQ);
 localQ.copy(parentWorldQ).invert().multiply(desiredWorldQ);
 entry.bone.quaternion.slerp(localQ,.32);
 vrm.scene.updateMatrixWorld(true);
}
// 全身の姿勢ランドマークを、対応するVRMボーンへ順番に反映します。
function applyPose(pose){
 if(!vrm||!pose?.landmarks)return;
 for(const spec of boneSpecs)applyBoneDirection(spec.name,pose);
}
// 手の各指のランドマークから、VRMの指ボーンの向きを更新します。
function applyHands(hands){
 if(!vrm||!hands)return;
 for(const spec of fingerSpecs){
  const points=hands[spec.side];const entry=retargetBones.get(spec.key);
  if(!points||!entry||!points[spec.from]||!points[spec.to])continue;
  const a=points[spec.from],b=points[spec.to];
  const from=new THREE.Vector3((a[0]-.5)*2,(.5-a[1])*2,-a[2]*2);
  const to=new THREE.Vector3((b[0]-.5)*2,(.5-b[1])*2,-b[2]*2);
  tmpDir.subVectors(to,from);if(tmpDir.length()<.015)continue;tmpDir.normalize();
  deltaQ.setFromUnitVectors(entry.restDirection,tmpDir);
  desiredWorldQ.copy(deltaQ).multiply(entry.restWorldQuaternion);
  entry.bone.parent.getWorldQuaternion(parentWorldQ);
  localQ.copy(parentWorldQ).invert().multiply(desiredWorldQ);
  entry.bone.quaternion.slerp(localQ,.28);vrm.scene.updateMatrixWorld(true);
 }
}
// MediaPipeの表情名をVRMの表情プリセット名へ対応付けます。
const faceMap={eyeBlinkLeft:'blinkLeft',eyeBlinkRight:'blinkRight',jawOpen:'aa',mouthSmileLeft:'happy',mouthSmileRight:'happy',browInnerUp:'surprised',browDownLeft:'angry',browDownRight:'angry'};
function applyFace(face){if(!vrm?.expressionManager)return;for(const dst of new Set(Object.values(faceMap))){try{vrm.expressionManager.setValue(dst,0)}catch{}}if(!face?.blendshapes)return;const sums={};for(const [src,dst] of Object.entries(faceMap))sums[dst]=Math.max(sums[dst]||0,face.blendshapes[src]||0);for(const [name,value] of Object.entries(sums)){try{vrm.expressionManager.setValue(name,Math.min(1,value))}catch{}}}
// 毎フレーム、操作コントロール・VRM更新・描画とFPS表示を行います。
function animate(){requestAnimationFrame(animate);controls.update();if(vrm)vrm.update(1/60);renderer.render(scene,camera);frameCount++;const now=performance.now();if(now-lastFps>1000){$('fps').textContent=`${Math.round(frameCount*1000/(now-lastFps))} FPS`;frameCount=0;lastFps=now}}animate();
// WebSocketでPython側から認識結果を受け取り、画面表示とアバターへ反映します。
let ws;function connect(){const proto=location.protocol==='https:'?'wss':'ws';ws=new WebSocket(`${proto}://${location.host}/ws`);ws.onopen=()=>$('connection').textContent='Python接続中';ws.onclose=()=>{$('connection').textContent='再接続待ち';setTimeout(connect,1500)};ws.onmessage=e=>{const d=JSON.parse(e.data);$('inputStatus').textContent=d.status||'待機中';$('poseStatus').textContent=d.pose?'検出':'未検出';$('faceStatus').textContent=d.face?'検出':'未検出';$('handStatus').textContent=d.hands&&Object.keys(d.hands).length?`${Object.keys(d.hands).length}本の手を検出`:'未検出';if(d.preview){$('preview').src='data:image/jpeg;base64,'+d.preview;$('preview').style.visibility='visible'}else{$('preview').removeAttribute('src');$('preview').style.visibility='hidden'}if(d.pose)applyPose(d.pose);if(d.hands)applyHands(d.hands);if(d.face)applyFace(d.face)}}connect();
// Python側のHTTP APIを呼び出し、エラー応答を画面で扱える例外にします。
async function api(path,body){const r=await fetch(path,{method:'POST',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined});const data=await r.json();if(!r.ok)throw new Error(data.detail||'操作に失敗しました');return data}
$('camera').onclick=async()=>{try{await api('/api/camera');message('Webカメラを開始しました')}catch(e){message(e.message)}};
$('stop').onclick=async()=>{try{await api('/api/stop');$('preview').removeAttribute('src');$('preview').style.visibility='hidden';$('inputStatus').textContent='待機中';$('poseStatus').textContent='未検出';$('faceStatus').textContent='未検出';$('handStatus').textContent='未検出';message('カメラを停止しました。映像は画面から消えました。')}catch(e){message(e.message)}};
$('record').onclick=async()=>{try{await api('/api/record/start');message('モーション記録中です')}catch(e){message(e.message)}};
$('recordStop').onclick=async()=>{try{const d=await api('/api/record/stop');message(`${d.frames}フレーム保存しました。保存先: ${d.folder}（JSON・BVH）`);refresh()}catch(e){message(e.message)}};
// 保存済みモーションの一覧を取得し、再生選択欄を更新します。
async function refresh(){try{const d=await (await fetch('/api/recordings')).json();$('recordings').innerHTML='<option value="">保存データを選択</option>'+d.files.map(f=>`<option value="${f.replaceAll('&','&amp;').replaceAll('\"','&quot;').replaceAll('<','&lt;')}">${f}</option>`).join('')}catch(e){message(e.message)}}
$('reload').onclick=refresh;$('play').onclick=async()=>{try{const f=$('recordings').value;if(!f)throw Error('再生するJSONを選択してください');const d=await api('/api/motion/load',{filename:f});message(`${d.frames}フレームを再生します`)}catch(e){message(e.message)}};
$('playStop').onclick=async()=>{try{await api('/api/play/stop');message('再生を停止しました')}catch(e){message(e.message)}};refresh();

