from typing import Any

class BodyLanguageError(Exception):
    pass


class BodyLanguageAnalyzer:
    def __init__(self):
        try:
            import cv2
            import numpy as np
            import mediapipe as mp
            self.cv2 = cv2
            self.np = np
            self.mp = mp
            try: self.face_detection = mp.solutions.face_detection.FaceDetection(model_selection=0, min_detection_confidence=0.55)
            except Exception: self.face_detection = None
            try: self.face_mesh = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=2, refine_landmarks=True, min_detection_confidence=0.5, min_tracking_confidence=0.5)
            except Exception: self.face_mesh = None
            try: self.pose = mp.solutions.pose.Pose(static_image_mode=True, model_complexity=0, min_detection_confidence=0.5, min_tracking_confidence=0.5)
            except Exception: self.pose = None
            try: self.hands = mp.solutions.hands.Hands(static_image_mode=True, max_num_hands=2, min_detection_confidence=0.5, min_tracking_confidence=0.5)
            except Exception: self.hands = None
        except Exception as exc:
            raise BodyLanguageError("MediaPipe is not available on the backend.") from exc

    @staticmethod
    def _score(value: float) -> float:
        return round(max(0.0, min(100.0, value)), 1)

    def analyze(self, image_bytes: bytes) -> dict[str, Any]:
        cv2, np = self.cv2, self.np
        image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise BodyLanguageError("The webcam frame could not be decoded.")
        image = cv2.resize(image, (min(640, image.shape[1]), min(480, image.shape[0])))
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_result = self.face_detection.process(rgb) if self.face_detection else None
        mesh_result = self.face_mesh.process(rgb) if self.face_mesh else None
        pose_result = self.pose.process(rgb) if self.pose else None
        hands_result = self.hands.process(rgb) if self.hands else None
        warnings: list[str] = []
        face_visible = bool(face_result and face_result.detections)
        multiple_faces = len(face_result.detections or []) > 1 if face_result else False
        if not face_visible: warnings.append("Face not detected")
        if multiple_faces: warnings.append("Multiple faces detected")
        face_box = None
        if face_visible:
            box = face_result.detections[0].location_data.relative_bounding_box
            face_box = {"x": max(0, box.xmin), "y": max(0, box.ymin), "width": min(1, box.width), "height": min(1, box.height)}
            if box.width < 0.16: warnings.append("Too far from camera")
            if box.width > 0.7: warnings.append("Too close to camera")

        eye_contact = 0.0
        smile = 0.0
        blink_rate = 0.0
        head_pose = {"yaw": 0.0, "pitch": 0.0, "roll": 0.0}
        face_points: list[dict[str, float]] = []
        if mesh_result and mesh_result.multi_face_landmarks:
            landmarks = mesh_result.multi_face_landmarks[0].landmark
            face_points = [{"x": round(landmarks[i].x, 4), "y": round(landmarks[i].y, 4)} for i in [1, 33, 61, 152, 263, 291, 468, 473]]
            left_iris, right_iris = landmarks[468], landmarks[473]
            left_ratio = (left_iris.x - landmarks[33].x) / max(0.001, landmarks[133].x - landmarks[33].x)
            right_ratio = (right_iris.x - landmarks[362].x) / max(0.001, landmarks[263].x - landmarks[362].x)
            vertical = ((left_iris.y + right_iris.y) / 2) - ((landmarks[159].y + landmarks[386].y) / 2)
            eye_contact = self._score(100 - abs(left_ratio - 0.5) * 160 - abs(right_ratio - 0.5) * 160 - abs(vertical) * 250)
            mouth_width = abs(landmarks[291].x - landmarks[61].x)
            face_width = abs(landmarks[263].x - landmarks[33].x)
            smile = self._score((mouth_width / max(0.001, face_width) - 0.28) * 240)
            left_ear = abs(landmarks[159].y - landmarks[145].y) / max(0.001, abs(landmarks[33].x - landmarks[133].x))
            right_ear = abs(landmarks[386].y - landmarks[374].y) / max(0.001, abs(landmarks[362].x - landmarks[263].x))
            if (left_ear + right_ear) / 2 < 0.16: blink_rate = 60.0
            try:
                model_points = np.array([(0.0, 0.0, 0.0), (0.0, -330.0, -65.0), (-225.0, 170.0, -135.0), (225.0, 170.0, -135.0), (-150.0, -150.0, -125.0), (150.0, -150.0, -125.0)], dtype=np.float64)
                image_points = np.array([(landmarks[i].x * image.shape[1], landmarks[i].y * image.shape[0]) for i in [1, 152, 33, 263, 61, 291]], dtype=np.float64)
                camera = np.array([[image.shape[1], 0, image.shape[1] / 2], [0, image.shape[1], image.shape[0] / 2], [0, 0, 1]], dtype=np.float64)
                success, rotation, _ = cv2.solvePnP(model_points, image_points, camera, np.zeros((4, 1)), flags=cv2.SOLVEPNP_ITERATIVE)
                if success:
                    matrix, _ = cv2.Rodrigues(rotation); angles = cv2.RQDecomp3x3(matrix)[0]
                    head_pose = {"pitch": round(float(angles[0]), 1), "yaw": round(float(angles[1]), 1), "roll": round(float(angles[2]), 1)}
                    if abs(angles[1]) > 22 or abs(angles[0]) > 20: warnings.append("Looking away")
            except Exception:
                pass
        else:
            warnings.append("Face landmarks unavailable")
        posture = 0.0
        if pose_result and pose_result.pose_landmarks:
            pl = pose_result.pose_landmarks.landmark
            left_shoulder, right_shoulder = pl[self.mp.solutions.pose.PoseLandmark.LEFT_SHOULDER], pl[self.mp.solutions.pose.PoseLandmark.RIGHT_SHOULDER]
            left_hip, right_hip = pl[self.mp.solutions.pose.PoseLandmark.LEFT_HIP], pl[self.mp.solutions.pose.PoseLandmark.RIGHT_HIP]
            shoulder_angle = abs(np.degrees(np.arctan2(right_shoulder.y - left_shoulder.y, right_shoulder.x - left_shoulder.x)))
            posture = self._score(100 - abs(shoulder_angle) * 1.7 - max(0, ((left_shoulder.y + right_shoulder.y) / 2 - (left_hip.y + right_hip.y) / 2) - 0.18) * 120)
            if posture < 55: warnings.append("Poor posture")
        else:
            warnings.append("Posture not visible")
        hands_visible = bool(hands_result and hands_result.multi_hand_landmarks)
        if not hands_visible: warnings.append("Hands not visible")
        attention = self._score((eye_contact * 0.7) + (100 if face_visible else 0) * 0.3)
        confidence = self._score(eye_contact * 0.3 + posture * 0.25 + attention * 0.2 + (100 if face_visible else 0) * 0.2 + (100 if hands_visible else 45) * 0.05)
        return {"eye_contact": eye_contact, "posture": posture, "head_pose": head_pose, "smile": smile, "blink_rate": blink_rate, "attention": attention, "confidence": confidence, "face_visible": face_visible, "hands_visible": hands_visible, "face_box": face_box, "face_landmarks": face_points, "warnings": sorted(set(warnings)), "multiple_faces": multiple_faces}


_analyzer: BodyLanguageAnalyzer | None = None


def analyze_frame(image_bytes: bytes) -> dict[str, Any]:
    global _analyzer
    if _analyzer is None:
        _analyzer = BodyLanguageAnalyzer()
    return _analyzer.analyze(image_bytes)
