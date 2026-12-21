from django.urls import path
from . import views

# مسارات الرسوم الإضافية والفواتير والمدفوعات وتقرير الإيرادات
urlpatterns = [
    path('charges/add/<str:reservation_no>/', views.add_charge_view, name='add_charge'),
    path('invoices/', views.invoice_list_view, name='invoice_list'),
    path('invoices/<str:invoice_no>/', views.invoice_detail_view, name='invoice_detail'),
    path('reports/revenue/', views.revenue_report_view, name='revenue_report'),
]
