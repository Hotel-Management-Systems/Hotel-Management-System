from django.contrib import admin
from .models import User, Guest

# تسجيل موديلات الحسابات في لوحة تحكم Django
admin.site.register(User)
admin.site.register(Guest)
