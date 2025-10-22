from django.urls import path,include
from . import views




urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('verify-otp/<int:user_id>/', views.verify_otp_view, name='verify_otp'),
    path('resend-otp/<int:user_id>/', views.resend_otp_view, name='resend_otp'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('reset-password/<str:token>/', views.reset_password_view, name='reset_password'),
    path('api/otp-timer/<int:user_id>/', views.get_otp_timer, name='get_otp_timer'),
    


]
