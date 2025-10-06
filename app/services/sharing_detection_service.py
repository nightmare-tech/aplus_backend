import hashlib
import re
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models import Submission, Assignment
from app.models.user_model import User
import logging

logger = logging.getLogger(__name__)

class SharingDetectionService:
    """
    Service to detect and prevent assignment sharing
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def detect_similar_submissions(self, submission_id: int) -> List[Dict[str, Any]]:
        """
        Detect submissions with similar content (potential sharing)
        """
        current_submission = self.db.query(Submission).filter(
            Submission.id == submission_id
        ).first()
        
        if not current_submission:
            return []
        
        # Get all submissions for the same assignment
        assignment_submissions = self.db.query(Submission).filter(
            Submission.assignment_id == current_submission.assignment_id,
            Submission.id != submission_id
        ).all()
        
        similar_submissions = []
        
        for submission in assignment_submissions:
            similarity_score = self._calculate_similarity(
                current_submission, 
                submission
            )
            
            if similarity_score > 0.8:  # 80% similarity threshold
                similar_submissions.append({
                    'submission_id': submission.id,
                    'student_name': f"{submission.student.first_name} {submission.student.last_name}",
                    'similarity_score': similarity_score,
                    'submitted_at': submission.submitted_at,
                    'file_name': submission.file_name
                })
        
        return similar_submissions
    
    def _calculate_similarity(self, submission1: Submission, submission2: Submission) -> float:
        """
        Calculate similarity between two submissions
        """
        # Method 1: File name similarity
        name_similarity = self._calculate_text_similarity(
            submission1.file_name, 
            submission2.file_name
        )
        
        # Method 2: File size similarity (if available)
        size_similarity = 0.0
        if hasattr(submission1, 'file_size') and hasattr(submission2, 'file_size'):
            if submission1.file_size and submission2.file_size:
                size_diff = abs(submission1.file_size - submission2.file_size)
                max_size = max(submission1.file_size, submission2.file_size)
                size_similarity = 1.0 - (size_diff / max_size) if max_size > 0 else 0.0
        
        # Method 3: Submission time proximity (submissions close in time)
        time_similarity = 0.0
        if submission1.submitted_at and submission2.submitted_at:
            time_diff = abs((submission1.submitted_at - submission2.submitted_at).total_seconds())
            # If submitted within 1 hour, consider it suspicious
            if time_diff < 3600:  # 1 hour
                time_similarity = 1.0 - (time_diff / 3600)
        
        # Method 4: Student notes similarity
        notes_similarity = 0.0
        if submission1.notes and submission2.notes:
            notes_similarity = self._calculate_text_similarity(
                submission1.notes, 
                submission2.notes
            )
        
        # Weighted average of all similarity measures
        total_similarity = (
            name_similarity * 0.3 +
            size_similarity * 0.2 +
            time_similarity * 0.2 +
            notes_similarity * 0.3
        )
        
        return total_similarity
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate text similarity using simple character-based comparison
        """
        if not text1 or not text2:
            return 0.0
        
        # Convert to lowercase and remove special characters
        text1_clean = re.sub(r'[^a-zA-Z0-9]', '', text1.lower())
        text2_clean = re.sub(r'[^a-zA-Z0-9]', '', text2.lower())
        
        if not text1_clean or not text2_clean:
            return 0.0
        
        # Simple character-based similarity
        common_chars = set(text1_clean) & set(text2_clean)
        total_chars = set(text1_clean) | set(text2_clean)
        
        if not total_chars:
            return 0.0
        
        return len(common_chars) / len(total_chars)
    
    def detect_suspicious_patterns(self, assignment_id: int) -> List[Dict[str, Any]]:
        """
        Detect suspicious patterns in assignment submissions
        """
        submissions = self.db.query(Submission).filter(
            Submission.assignment_id == assignment_id
        ).all()
        
        suspicious_patterns = []
        
        # Pattern 1: Multiple submissions with identical file names
        file_names = [sub.file_name for sub in submissions]
        name_counts = {}
        for name in file_names:
            name_counts[name] = name_counts.get(name, 0) + 1
        
        for name, count in name_counts.items():
            if count > 1:
                suspicious_submissions = [sub for sub in submissions if sub.file_name == name]
                suspicious_patterns.append({
                    'pattern': 'identical_file_names',
                    'description': f'Multiple submissions with identical file name: {name}',
                    'count': count,
                    'submissions': [
                        {
                            'id': sub.id,
                            'student': f"{sub.student.first_name} {sub.student.last_name}",
                            'submitted_at': sub.submitted_at
                        } for sub in suspicious_submissions
                    ]
                })
        
        # Pattern 2: Submissions submitted very close in time
        submissions_sorted = sorted(submissions, key=lambda x: x.submitted_at)
        for i in range(len(submissions_sorted) - 1):
            current = submissions_sorted[i]
            next_sub = submissions_sorted[i + 1]
            
            time_diff = (next_sub.submitted_at - current.submitted_at).total_seconds()
            if time_diff < 300:  # 5 minutes
                suspicious_patterns.append({
                    'pattern': 'close_submission_times',
                    'description': f'Submissions submitted within 5 minutes of each other',
                    'submissions': [
                        {
                            'id': current.id,
                            'student': f"{current.student.first_name} {current.student.last_name}",
                            'submitted_at': current.submitted_at
                        },
                        {
                            'id': next_sub.id,
                            'student': f"{next_sub.student.first_name} {next_sub.student.last_name}",
                            'submitted_at': next_sub.submitted_at
                        }
                    ]
                })
        
        return suspicious_patterns
    
    def generate_sharing_report(self, assignment_id: int) -> Dict[str, Any]:
        """
        Generate a comprehensive sharing detection report for an assignment
        """
        assignment = self.db.query(Assignment).filter(Assignment.id == assignment_id).first()
        if not assignment:
            return {}
        
        submissions = self.db.query(Submission).filter(
            Submission.assignment_id == assignment_id
        ).all()
        
        # Detect suspicious patterns
        suspicious_patterns = self.detect_suspicious_patterns(assignment_id)
        
        # Check for similar submissions
        similar_groups = []
        processed_submissions = set()
        
        for submission in submissions:
            if submission.id in processed_submissions:
                continue
            
            similar_submissions = self.detect_similar_submissions(submission.id)
            if similar_submissions:
                similar_groups.append({
                    'reference_submission': {
                        'id': submission.id,
                        'student': f"{submission.student.first_name} {submission.student.last_name}",
                        'file_name': submission.file_name
                    },
                    'similar_submissions': similar_submissions
                })
                
                # Mark all similar submissions as processed
                processed_submissions.add(submission.id)
                for similar in similar_submissions:
                    processed_submissions.add(similar['submission_id'])
        
        return {
            'assignment_id': assignment_id,
            'assignment_title': assignment.title,
            'total_submissions': len(submissions),
            'suspicious_patterns': suspicious_patterns,
            'similar_submission_groups': similar_groups,
            'risk_score': self._calculate_risk_score(suspicious_patterns, similar_groups)
        }
    
    def _calculate_risk_score(self, suspicious_patterns: List, similar_groups: List) -> float:
        """
        Calculate overall risk score for assignment sharing (0-100)
        """
        risk_score = 0.0
        
        # Add risk from suspicious patterns
        risk_score += len(suspicious_patterns) * 10
        
        # Add risk from similar submissions
        for group in similar_groups:
            risk_score += len(group['similar_submissions']) * 15
        
        return min(risk_score, 100.0)
    
    def auto_detect_and_flag(self, submission_id: int) -> bool:
        """
        Automatically detect and flag suspicious submissions
        """
        similar_submissions = self.detect_similar_submissions(submission_id)
        
        if similar_submissions:
            # Flag the submission as potentially shared
            submission = self.db.query(Submission).filter(Submission.id == submission_id).first()
            if submission:
                submission.is_shared = True
                self.db.commit()
                
                # Log the detection
                logger.warning(f"Auto-detected potential sharing for submission {submission_id}")
                
                return True
        
        return False
