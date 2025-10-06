import hashlib
import secrets
from datetime import datetime
from typing import Dict, Any
from sqlalchemy.orm import Session
from app.models import Assignment, User, Class

class WatermarkService:
    """
    Service to add watermarks to assignments to prevent unauthorized sharing
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def generate_watermark_data(self, assignment: Assignment, user: User) -> Dict[str, Any]:
        """
        Generate watermark data for an assignment
        """
        # Create unique watermark ID
        watermark_id = self._generate_watermark_id(assignment, user)
        
        # Generate watermark text
        watermark_text = self._generate_watermark_text(assignment, user)
        
        # Create access token for secure access
        access_token = self._generate_access_token(assignment, user)
        
        # Generate organization info
        org_info = self._get_organization_info(assignment)
        
        return {
            'watermark_id': watermark_id,
            'watermark_text': watermark_text,
            'access_token': access_token,
            'organization_info': org_info,
            'created_at': datetime.now().isoformat(),
            'expires_at': self._calculate_expiry_date(assignment),
            'security_level': self._determine_security_level(assignment)
        }
    
    def _generate_watermark_id(self, assignment: Assignment, user: User) -> str:
        """
        Generate unique watermark ID based on assignment and user
        """
        data = f"{assignment.id}_{user.id}_{assignment.created_at}_{secrets.token_hex(8)}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _generate_watermark_text(self, assignment: Assignment, user: User) -> str:
        """
        Generate watermark text with organization branding
        """
        class_name = assignment.owner_class.name if assignment.owner_class else "Unknown Class"
        teacher_name = f"{user.first_name} {user.last_name}"
        
        watermark_lines = [
            "=" * 60,
            "A+ ACADEMY - CONFIDENTIAL ASSIGNMENT",
            "=" * 60,
            f"Assignment: {assignment.title}",
            f"Class: {class_name}",
            f"Teacher: {teacher_name}",
            f"Created: {assignment.created_at.strftime('%Y-%m-%d %H:%M')}",
            f"Due Date: {assignment.due_date.strftime('%Y-%m-%d %H:%M') if assignment.due_date else 'No due date'}",
            "",
            "⚠️  CONFIDENTIAL - DO NOT SHARE OUTSIDE ORGANIZATION ⚠️",
            "",
            "This assignment is the intellectual property of A+ Academy.",
            "Unauthorized distribution is strictly prohibited.",
            "Violation may result in academic penalties.",
            "",
            f"Watermark ID: {self._generate_watermark_id(assignment, user)}",
            f"Access Token: {self._generate_access_token(assignment, user)[:8]}...",
            "=" * 60
        ]
        
        return "\n".join(watermark_lines)
    
    def _generate_access_token(self, assignment: Assignment, user: User) -> str:
        """
        Generate secure access token
        """
        data = f"{assignment.id}_{user.id}_{assignment.created_at}_{secrets.token_hex(16)}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    def _get_organization_info(self, assignment: Assignment) -> Dict[str, str]:
        """
        Get organization information for watermark
        """
        return {
            'name': 'A+ Academy',
            'website': 'https://aplusacademy.com',
            'email': 'info@aplusacademy.com',
            'phone': '+1 (555) 123-4567',
            'address': '123 Education Street, Learning City, LC 12345',
            'academic_year': '2024-2025',
            'institution_id': 'A+ACAD-2024'
        }
    
    def _calculate_expiry_date(self, assignment: Assignment) -> str:
        """
        Calculate when the watermark expires (typically after course ends)
        """
        # Set expiry to 1 year after assignment creation
        expiry = assignment.created_at.replace(year=assignment.created_at.year + 1)
        return expiry.isoformat()
    
    def _determine_security_level(self, assignment: Assignment) -> str:
        """
        Determine security level based on assignment type
        """
        # This could be enhanced based on assignment content or class level
        return "HIGH"  # All assignments are high security
    
    def create_watermarked_assignment_url(self, assignment: Assignment, user: User) -> str:
        """
        Create a watermarked version of the assignment URL
        """
        watermark_data = self.generate_watermark_data(assignment, user)
        
        # Create a secure URL with watermark parameters
        base_url = assignment.google_drive_file_url if assignment.has_google_drive_file else ""
        
        if not base_url:
            return base_url
        
        # Add watermark parameters to URL
        watermark_params = {
            'wmid': watermark_data['watermark_id'],
            'token': watermark_data['access_token'],
            'org': 'aplusacademy',
            'level': watermark_data['security_level'].lower()
        }
        
        # Note: This is a simplified approach. In practice, you'd need to:
        # 1. Create a watermarked version of the file
        # 2. Store it securely
        # 3. Return a secure URL to access it
        
        return f"{base_url}&watermark=true&{self._encode_params(watermark_params)}"
    
    def _encode_params(self, params: Dict[str, str]) -> str:
        """
        Encode watermark parameters for URL
        """
        return "&".join([f"{k}={v}" for k, v in params.items()])
    
    def validate_watermark_access(self, watermark_id: str, access_token: str) -> bool:
        """
        Validate if someone has legitimate access to watermarked content
        """
        # In a real implementation, you'd:
        # 1. Check if the watermark_id exists in the database
        # 2. Verify the access_token is valid
        # 3. Check if the access hasn't expired
        # 4. Log the access attempt
        
        return True  # Simplified for now
    
    def generate_watermark_overlay(self, assignment: Assignment, user: User) -> str:
        """
        Generate HTML/CSS watermark overlay for web display
        """
        watermark_data = self.generate_watermark_data(assignment, user)
        
        return f"""
        <div style="
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            font-family: Arial, sans-serif;
            z-index: 9999;
            display: flex;
            align-items: center;
            justify-content: center;
            text-align: center;
            pointer-events: none;
        ">
            <div style="
                background: rgba(255, 0, 0, 0.9);
                padding: 20px;
                border-radius: 10px;
                border: 3px solid #fff;
                max-width: 80%;
                font-size: 14px;
                line-height: 1.4;
            ">
                <h2 style="margin: 0 0 15px 0; color: #fff;">⚠️ CONFIDENTIAL ASSIGNMENT ⚠️</h2>
                <p style="margin: 5px 0;"><strong>A+ Academy - {assignment.title}</strong></p>
                <p style="margin: 5px 0;">Teacher: {user.first_name} {user.last_name}</p>
                <p style="margin: 5px 0;">Class: {assignment.owner_class.name if assignment.owner_class else 'Unknown'}</p>
                <p style="margin: 5px 0; font-size: 12px;">Watermark ID: {watermark_data['watermark_id']}</p>
                <p style="margin: 15px 0 5px 0; font-weight: bold;">DO NOT SHARE OUTSIDE ORGANIZATION</p>
                <p style="margin: 5px 0; font-size: 12px;">Unauthorized distribution is prohibited</p>
            </div>
        </div>
        """
    
    def create_watermark_metadata(self, assignment: Assignment, user: User) -> Dict[str, Any]:
        """
        Create metadata for watermarking (for file headers, etc.)
        """
        watermark_data = self.generate_watermark_data(assignment, user)
        
        return {
            'title': f"[CONFIDENTIAL] {assignment.title}",
            'author': f"A+ Academy - {user.first_name} {user.last_name}",
            'subject': f"Assignment for {assignment.owner_class.name if assignment.owner_class else 'Unknown Class'}",
            'keywords': 'A+ Academy, Confidential, Assignment, Academic',
            'creator': 'A+ Academy Learning Management System',
            'producer': 'A+ Academy Assignment System',
            'watermark_id': watermark_data['watermark_id'],
            'access_token': watermark_data['access_token'],
            'organization': watermark_data['organization_info']['name'],
            'security_level': watermark_data['security_level'],
            'created_date': assignment.created_at.isoformat(),
            'expiry_date': watermark_data['expires_at']
        }
