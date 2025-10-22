from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
import secrets
from datetime import timedelta

class User(AbstractUser):
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']
    
    def __str__(self):
        return self.email
    
    def generate_otp(self):
        # Generate a 6-digit OTP
        otp = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        
        # Delete any existing OTP for this user
        OTP.objects.filter(user=self, is_used=False).delete()
        
        # Create new OTP
        otp_record = OTP.objects.create(
            user=self,
            otp=otp,
            expires_at=timezone.now() + timedelta(minutes=10)
        )
        
        return otp

class OTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    otp = models.CharField(max_length=6)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)
    
    def is_valid(self):
        return timezone.now() <= self.expires_at and not self.is_used
    
    def __str__(self):
        return f"OTP for {self.user.email}"

class PasswordResetToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    token = models.CharField(max_length=100, unique=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)
    
    def is_valid(self):
        return timezone.now() <= self.expires_at and not self.is_used
    
    def __str__(self):
        return f"Reset token for {self.user.email}"