# adminpanel/urls.py
from django.urls import path
from . import views

pp_name = 'adminpanel'

urlpatterns = [
    path('admin-login/', views.admin_login, name='admin_login'),
    path('admin-logout/', views.admin_logout, name='admin_logout'),
    path('admin-dashboard/', views.dashboard, name='dashboard'),
    
    # User Management
    path('admin-users/', views.user_list, name='user_list'),
    path('admin-users/toggle-block/<int:user_id>/', views.toggle_user_block, name='toggle_user_block'),
    
    # Category Management
    path('admin-categories/', views.category_list, name='category_list'),
    path('admin-categories/add/', views.category_add, name='category_add'),
    path('admin-categories/edit/<int:category_id>/', views.category_edit, name='category_edit'),
    path('admin-categories/delete/<int:category_id>/', views.category_delete, name='category_delete'),
    
    # Product Management
    path('admin-products/', views.product_list, name='product_list'),
    path('admin-products/add/', views.product_add, name='product_add'),
    path('admin-products/edit/<int:product_id>/', views.product_edit, name='product_edit'),
    path('admin-products/delete/<int:product_id>/', views.product_delete, name='product_delete'),

    # Order Management
    path('admin-orders/', views.order_list, name='order_list'),
    path('admin-orders/<int:order_id>/', views.order_detail, name='order_detail'),

    # Coupon Management
    path('admin-coupons/', views.coupon_list, name='coupon_list'),
    path('admin-coupons/add/', views.coupon_add, name='coupon_add'),
    path('admin-coupons/edit/<int:coupon_id>/', views.coupon_edit, name='coupon_edit'),
    path('admin-coupons/delete/<int:coupon_id>/', views.coupon_delete, name='coupon_delete'),
    path('admin-coupons/toggle/<int:coupon_id>/', views.coupon_toggle_active, name='coupon_toggle_active'),

    # Offer Management
    path('admin-offers/', views.offer_list, name='offer_list'),
    path('admin-offers/add/', views.offer_add, name='offer_add'),
    path('admin-offers/edit/<int:offer_id>/', views.offer_edit, name='offer_edit'),
    path('admin-offers/delete/<int:offer_id>/', views.offer_delete, name='offer_delete'),
    path('admin-offers/toggle/<int:offer_id>/', views.offer_toggle_active, name='offer_toggle_active'),
]