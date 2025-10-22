from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import User, OTP, PasswordResetToken
from .forms import (
    CustomUserCreationForm, 
    CustomAuthenticationForm, 
    OTPForm, 
    ForgotPasswordForm,
    ResetPasswordForm
)
from .utils import send_otp_email, send_password_reset_email, generate_reset_token

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            # Try to authenticate with email
            user = authenticate(request, email=username, password=password)
            if user is None:
                # Try with username
                user = authenticate(request, username=username, password=password)
            
            if user is not None:
                if user.is_verified:
                    login(request, user)
                    return redirect('home')
                else:
                    messages.warning(request, 'Please verify your email before logging in.')
                    return redirect('verify_otp', user_id=user.id)
            else:
                messages.error(request, 'Invalid email or password.')
    else:
        form = CustomAuthenticationForm()
    
    return render(request, 'userauth/login.html', {'form': form})

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = True
            user.save()
            
            # Generate and send OTP
            otp = user.generate_otp()
            send_otp_email(user, otp)
            
            messages.success(request, 'Account created successfully! Please check your email for verification OTP.')
            return redirect('verify_otp', user_id=user.id)
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'userauth/signup.html', {'form': form})

def verify_otp_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if user.is_verified:
        messages.info(request, 'Email already verified. Please login.')
        return redirect('login')
    
    if request.method == 'POST':
        form = OTPForm(request.POST)
        if form.is_valid():
            otp_code = form.cleaned_data['otp']
            otp_record = OTP.objects.filter(user=user, is_used=False).first()
            
            if otp_record and otp_record.is_valid() and otp_record.otp == otp_code:
                user.is_verified = True
                user.save()
                otp_record.is_used = True
                otp_record.save()
                
                messages.success(request, 'Email verified successfully! You can now login.')
                return redirect('login')
            else:
                messages.error(request, 'Invalid or expired OTP. Please try again.')
    else:
        form = OTPForm()
    
    return render(request, 'userauth/verify_otp.html', {
        'form': form, 
        'user_id': user_id, 
        'user': user
    })

def resend_otp_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if user.is_verified:
        messages.info(request, 'Email already verified.')
        return redirect('login')
    
    # Generate new OTP
    otp = user.generate_otp()
    send_otp_email(user, otp)
    
    messages.success(request, 'New OTP sent to your email.')
    return redirect('verify_otp', user_id=user_id)

def forgot_password_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                reset_token = generate_reset_token(user)
                send_password_reset_email(request, user, reset_token)
                
                messages.info(request, 'If an account with that email exists, a password reset link has been sent.')
                return redirect('login')
            except User.DoesNotExist:
                # Don't reveal whether email exists
                messages.info(request, 'If an account with that email exists, a password reset link has been sent.')
                return redirect('login')
    else:
        form = ForgotPasswordForm()
    
    return render(request, 'userauth/forgot_password.html', {'form': form})

def reset_password_view(request, token):
    if request.user.is_authenticated:
        return redirect('home')
    
    reset_token = get_object_or_404(PasswordResetToken, token=token)
    
    if not reset_token.is_valid():
        messages.error(request, 'Invalid or expired reset token.')
        return redirect('forgot_password')
    
    if request.method == 'POST':
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            user = reset_token.user
            password = form.cleaned_data['password']
            user.set_password(password)
            user.save()
            
            reset_token.is_used = True
            reset_token.save()
            
            messages.success(request, 'Password reset successfully! You can now login with your new password.')
            return redirect('login')
    else:
        form = ResetPasswordForm()
    
    return render(request, 'userauth/reset_password.html', {'form': form, 'token': token})

@login_required
def home_view(request):
    return render(request, 'userauth/home.html')

def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')

@csrf_exempt
def get_otp_timer(request, user_id):
    if request.method == 'GET':
        user = get_object_or_404(User, id=user_id)
        otp_record = OTP.objects.filter(user=user, is_used=False).first()
        
        if otp_record and otp_record.is_valid():
            time_left = (otp_record.expires_at - timezone.now()).total_seconds()
            return JsonResponse({'time_left': int(time_left)})
        
        return JsonResponse({'time_left': 0})
