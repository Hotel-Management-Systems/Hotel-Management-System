from django.urls import path
from . import views

# مسارات الحجوزات للنزيل والاستقبال ولوحات التحكم
urlpatterns = [
    path('search/', views.search_availability_view, name='search_availability'),
    path('book/<slug:slug>/', views.book_confirm_view, name='book_confirm'),
    path('my/', views.my_reservations_view, name='my_reservations'),
    path('cancel/<str:reservation_no>/', views.cancel_reservation_view, name='cancel_reservation'),

    # مسارات الاستقبال والأدمن
    path('frontdesk/', views.reception_dashboard_view, name='reception_dashboard'),
    path('frontdesk/walk-in/', views.walk_in_booking_view, name='walk_in_booking'),
    path('frontdesk/list/', views.reception_reservations_view, name='reception_reservations'),
    path('frontdesk/detail/<str:reservation_no>/', views.staff_reservation_detail_view, name='staff_reservation_detail'),
    path('frontdesk/check-in/<str:reservation_no>/', views.check_in_view, name='check_in_reservation'),
    path('frontdesk/check-out/<str:reservation_no>/', views.check_out_view, name='check_out_reservation'),
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
]
