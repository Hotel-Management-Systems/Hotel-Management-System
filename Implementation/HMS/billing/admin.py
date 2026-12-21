from django.contrib import admin
from .models import Service, Charge, Invoice, Payment

# تسجيل موديلات الفواتير والمدفوعات
admin.site.register(Service)
admin.site.register(Charge)
admin.site.register(Invoice)
admin.site.register(Payment)
