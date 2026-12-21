from django.urls import path
from . import views

# مسارات الصفحات العامة وإدارة الغرف والإعدادات
urlpatterns = [
    path('', views.home_view, name='home'),
    path('about/', views.about_view, name='about'),
    path('rooms/', views.rooms_list_view, name='rooms_list'),
    path('rooms/<slug:slug>/', views.room_detail_view, name='room_detail'),
    path('contact/', views.contact_view, name='contact'),

    # مسارات الأدمن للغرف وأنواعها والإعدادات
    path('manage/room-types/', views.admin_room_types_view, name='admin_room_types'),
    path('manage/room-types/add/', views.admin_room_type_create_view, name='admin_room_type_add'),
    path('manage/room-types/<int:pk>/edit/', views.admin_room_type_edit_view, name='admin_room_type_edit'),
    path('manage/room-types/<int:pk>/toggle/', views.admin_room_type_toggle_view, name='admin_room_type_toggle'),

    path('manage/rooms/', views.admin_rooms_view, name='admin_rooms'),
    path('manage/rooms/add/', views.admin_room_create_view, name='admin_room_add'),
    path('manage/rooms/<int:pk>/edit/', views.admin_room_edit_view, name='admin_room_edit'),
    path('manage/rooms/<int:pk>/toggle/', views.admin_room_toggle_view, name='admin_room_toggle'),

    path('manage/settings/', views.admin_settings_view, name='admin_settings'),
]
