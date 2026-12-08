"""MediaPipe landmark indices and the VRM Humanoid retargeting target list.

The browser retargeter measures each VRM model's own rest pose and applies
world-space direction deltas, rather than replacing local bone rotations.
"""
# MediaPipe Pose Landmarkerが返す33点のうち、アバター制御で使う点の名前と番号です。
POSE = {
    'nose': 0, 'left_ear': 7, 'right_ear': 8,
    'left_shoulder': 11, 'right_shoulder': 12,
    'left_elbow': 13, 'right_elbow': 14,
    'left_wrist': 15, 'right_wrist': 16,
    'left_pinky': 17, 'right_pinky': 18,
    'left_index': 19, 'right_index': 20,
    'left_hip': 23, 'right_hip': 24,
    'left_knee': 25, 'right_knee': 26,
    'left_ankle': 27, 'right_ankle': 28,
    'left_foot': 31, 'right_foot': 32,
}
# VRM Humanoidで姿勢反映の対象にする身体ボーン名です。
BONES = [
    'spine', 'chest', 'neck',
    'leftShoulder', 'leftUpperArm', 'leftLowerArm', 'leftHand',
    'rightShoulder', 'rightUpperArm', 'rightLowerArm', 'rightHand',
    'leftUpperLeg', 'leftLowerLeg', 'leftFoot',
    'rightUpperLeg', 'rightLowerLeg', 'rightFoot',
]
