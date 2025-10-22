import secrets
from django.utils import timezone
from django.core.mail import send_mail
from django.urls import reverse
from django.conf import settings
from .models import PasswordResetToken

def send_otp_email(user, otp):
    """Send OTP email to user"""
    subject = "Your FormFit Verification OTP"
    message = f"""
    Hello {user.first_name},

    Your OTP for FormFit verification is: {otp}
    
    This OTP will expire in 10 minutes.
    
    If you didn't request this, please ignore this email.
    
    Best regards,
    FormFit Team
    """
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )

def send_password_reset_email(request, user, reset_token):
    """Send password reset email"""
    reset_url = request.build_absolute_uri(
        reverse('reset_password', kwargs={'token': reset_token})
    )
    
    subject = "FormFit Password Reset Request"
    message = f"""
    Hello {user.first_name},

    You requested a password reset for your FormFit account. Click the link below to reset your password:
    
    {reset_url}
    
    This link will expire in 1 hour.
    
    If you didn't request this, please ignore this email.
    
    Best regards,
    FormFit Team
    """
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )

def generate_reset_token(user):
    """Generate password reset token"""
    token = secrets.token_urlsafe(32)
    
    # Delete any existing tokens for this user
    PasswordResetToken.objects.filter(user=user, is_used=False).delete()
    
    # Create new token
    reset_token = PasswordResetToken.objects.create(
        user=user,
        token=token,
        expires_at=timezone.now() + timezone.timedelta(hours=1)
    )
    
    return token