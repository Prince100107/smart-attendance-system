import json
import numpy as np
import cv2
import mediapipe as mp
from extensions import db
from app.models import Student, RecognitionLog

class FaceService:
    
    _mp_face_mesh = None

    @classmethod
    def _get_face_mesh(cls):
        if cls._mp_face_mesh is None:
            cls._mp_face_mesh = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True,
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5
            )
        return cls._mp_face_mesh

    @classmethod
    def extract_landmarks(cls, image_bytes: bytes):
        """Extract normalized facial landmark feature vector using MediaPipe."""
        try:
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                return None, "Failed to decode image bytes."
                
            rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            face_mesh = cls._get_face_mesh()
            results = face_mesh.process(rgb_img)
            
            if not results.multi_face_landmarks:
                return None, "No face detected in the image."
                
            landmarks = results.multi_face_landmarks[0].landmark
            # Vectorize x, y, z landmark coordinates
            vec = []
            for lm in landmarks:
                vec.extend([lm.x, lm.y, lm.z])
                
            return vec, "Success"
        except Exception as e:
            return None, f"Error extracting face features: {str(e)}"

    @classmethod
    def register_face(cls, student_id: int, image_bytes: bytes):
        """Register reference facial embedding for a student."""
        student = Student.query.get(student_id)
        if not student:
            return False, "Student not found."
            
        vec, msg = cls.extract_landmarks(image_bytes)
        if not vec:
            log = RecognitionLog(student_id=student_id, status='NO_FACE', log_message=msg)
            db.session.add(log)
            db.session.commit()
            return False, msg
            
        student.face_embedding = json.dumps(vec)
        log = RecognitionLog(student_id=student_id, status='REGISTERED', confidence=1.0, log_message="Face profile enrolled.")
        db.session.add(log)
        db.session.commit()
        return True, "Facial reference profile registered successfully."

    @classmethod
    def verify_face(cls, student: Student, image_bytes: bytes, threshold: float = 0.85):
        """Verify student face against enrolled embedding."""
        if not student.face_embedding:
            return False, "No face embedding registered for this student.", 0.0
            
        target_vec, msg = cls.extract_landmarks(image_bytes)
        if not target_vec:
            log = RecognitionLog(student_id=student.id, status='NO_FACE', log_message=msg)
            db.session.add(log)
            db.session.commit()
            return False, msg, 0.0
            
        registered_vec = json.loads(student.face_embedding)
        
        # Calculate Cosine Similarity between facial vectors
        v1 = np.array(registered_vec, dtype=np.float32)
        v2 = np.array(target_vec, dtype=np.float32)
        
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        
        if norm1 == 0 or norm2 == 0:
            return False, "Invalid embedding vectors.", 0.0
            
        similarity = float(np.dot(v1, v2) / (norm1 * norm2))
        is_match = similarity >= threshold
        
        status_str = 'SUCCESS' if is_match else 'FAILED'
        log = RecognitionLog(
            student_id=student.id,
            status=status_str,
            confidence=similarity,
            log_message=f"Face verification {'passed' if is_match else 'failed'} with similarity {similarity:.4f}"
        )
        db.session.add(log)
        db.session.commit()
        
        return is_match, f"Face {'Verified' if is_match else 'Mismatch'} (Score: {similarity:.2f})", similarity
