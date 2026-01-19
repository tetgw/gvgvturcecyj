import math
from dataclasses import dataclass

import cv2
import mediapipe as mp


@dataclass
class EyeMetrics:
    left_ratio: float
    right_ratio: float
    left_open: bool
    right_open: bool


LEFT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
RIGHT_EYE_INDICES = [362, 385, 387, 263, 373, 380]


def _distance(point_a, point_b) -> float:
    return math.hypot(point_a[0] - point_b[0], point_a[1] - point_b[1])


def _eye_aspect_ratio(landmarks, eye_indices):
    p1, p2, p3, p4, p5, p6 = [landmarks[i] for i in eye_indices]
    vertical_1 = _distance(p2, p6)
    vertical_2 = _distance(p3, p5)
    horizontal = _distance(p1, p4)
    if horizontal == 0:
        return 0.0
    return (vertical_1 + vertical_2) / (2.0 * horizontal)


def calculate_eye_metrics(landmarks) -> EyeMetrics:
    left_ratio = _eye_aspect_ratio(landmarks, LEFT_EYE_INDICES)
    right_ratio = _eye_aspect_ratio(landmarks, RIGHT_EYE_INDICES)
    threshold = 0.23
    return EyeMetrics(
        left_ratio=left_ratio,
        right_ratio=right_ratio,
        left_open=left_ratio > threshold,
        right_open=right_ratio > threshold,
    )


def annotate_expression(frame, metrics: EyeMetrics, face_center, face_scale):
    eye_text = "Olhos abertos" if metrics.left_open and metrics.right_open else "Olhos fechados"
    cv2.putText(
        frame,
        f"{eye_text}",
        (face_center[0] - 120, face_center[1] - int(face_scale * 0.65)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (92, 246, 255),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        f"EAR L:{metrics.left_ratio:.2f} R:{metrics.right_ratio:.2f}",
        (face_center[0] - 120, face_center[1] + int(face_scale * 0.7)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (159, 107, 255),
        2,
        cv2.LINE_AA,
    )


def draw_face_mesh(frame, landmarks, connections, face_center, face_scale):
    for connection in connections:
        start = landmarks[connection[0]]
        end = landmarks[connection[1]]
        cv2.line(frame, start, end, (92, 246, 255), 1, cv2.LINE_AA)
    for point in landmarks:
        cv2.circle(frame, point, 1, (92, 246, 255), -1, cv2.LINE_AA)
    cv2.ellipse(
        frame,
        face_center,
        (int(face_scale * 0.7), int(face_scale * 0.9)),
        0,
        0,
        360,
        (159, 107, 255),
        2,
    )


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Não foi possível acessar a câmera.")

    mp_face_mesh = mp.solutions.face_mesh
    mesh = mp_face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
    )

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = mesh.process(rgb)
            if results.multi_face_landmarks:
                for face_landmarks in results.multi_face_landmarks:
                    h, w, _ = frame.shape
                    points = [
                        (int(lm.x * w), int(lm.y * h))
                        for lm in face_landmarks.landmark
                    ]
                    min_x = min(pt[0] for pt in points)
                    max_x = max(pt[0] for pt in points)
                    min_y = min(pt[1] for pt in points)
                    max_y = max(pt[1] for pt in points)
                    face_center = (int((min_x + max_x) / 2), int((min_y + max_y) / 2))
                    face_scale = max(max_x - min_x, max_y - min_y) / 2

                    draw_face_mesh(
                        frame,
                        points,
                        mp_face_mesh.FACEMESH_TESSELATION,
                        face_center,
                        face_scale,
                    )

                    metrics = calculate_eye_metrics(points)
                    annotate_expression(frame, metrics, face_center, face_scale)

            cv2.putText(
                frame,
                "FaceID Ultra Moderno - pressione Q para sair",
                (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (245, 247, 255),
                2,
                cv2.LINE_AA,
            )
            cv2.imshow("FaceID Ultra Moderno", frame)
            if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        mesh.close()


if __name__ == "__main__":
    main()
