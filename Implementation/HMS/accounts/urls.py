from django.urls import path
from . import views

# مسارات التسجيل والدخول وإدارة الموظفين
urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login_page'),
    path('logout/', views.logout_view, name='logout'),
    path('staff/', views.staff_list_view, name='admin_staff'),
    path('staff/add/', views.staff_create_view, name='admin_staff_add'),
    path('staff/<int:user_id>/edit/', views.staff_edit_view, name='admin_staff_edit'),
    path('staff/<int:user_id>/toggle/', views.staff_toggle_status_view, name='admin_staff_toggle'),
    path('staff/<int:user_id>/reset-password/', views.staff_reset_password_view, name='admin_staff_reset_password'),
]
