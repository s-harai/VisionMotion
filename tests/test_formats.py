"""JSONおよびBVHの保存形式が期待どおりかを確認する自動テストです。"""

import tempfile, unittest
from pathlib import Path
from motion.json_exporter import save_json, load_json
from motion.bvh_exporter import export_bvh, JOINTS, _rotation

# 保存形式の互換性を確認するテスト。実カメラやブラウザーを使わずに実行できます。
class FormatTests(unittest.TestCase):
 def frame(self,t=0):
  pts=[[.5,.5,0,1.0] for _ in range(33)]
  pts[11]=[.4,.3,0,1];pts[12]=[.6,.3,0,1];pts[23]=[.43,.55,0,1];pts[24]=[.57,.55,0,1]
  return {'timestamp':t,'pose':{'landmarks':pts,'world_landmarks':pts},'face':{'blendshapes':{'jawOpen':.2}}}
 # JSONを書き出して読み戻し、フレーム数と表情データが保持されることを確認します。
 def test_json_roundtrip(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.json';save_json([self.frame()],p); data=load_json(p)
   self.assertEqual(data['frame_count'],1);self.assertAlmostEqual(data['frames'][0]['face']['blendshapes']['jawOpen'],.2)
 # BVHの階層、フレーム数、チャンネル数が正しく出力されることを確認します。
 def test_bvh_structure_and_frame_count(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.bvh';export_bvh([self.frame(0),self.frame(.1)],p)
   s=p.read_text();self.assertIn('HIERARCHY',s);self.assertIn('ROOT Hips',s);self.assertIn('JOINT LeftArm',s);self.assertIn('Frames: 2',s);self.assertIn('Frame Time:',s)
   motion=s.split('MOTION\n',1)[1].splitlines(); self.assertEqual(len(motion[2:]),2)
   expected=sum(len(x[3]) for x in JOINTS)
   self.assertEqual(len(motion[2].split()),expected)
   self.assertEqual(len(motion[3].split()),expected)
 def test_bvh_uses_correct_torso_and_arm_segments(self):
  pose=self.frame()['pose']['landmarks']
  self.assertAlmostEqual(_rotation('Spine',pose)[0],0.0,places=4)
  self.assertNotAlmostEqual(_rotation('LeftArm',pose)[0],0.0,places=2)

if __name__=='__main__': unittest.main()
