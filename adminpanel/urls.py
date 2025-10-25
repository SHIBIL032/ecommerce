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
]