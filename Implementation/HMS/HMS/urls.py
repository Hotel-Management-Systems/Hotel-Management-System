from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

# ربط مسارات التطبيقات الأربعة مع المشروع الرئيسي
urlpatterns = [
    path('', include('rooms.urls')),
    path('accounts/', include('accounts.urls')),
    path('reservations/', include('reservations.urls')),
    path('billing/', include('billing.urls')),
    path('django-admin/', admin.site.urls),
]

# صفحات الأخطاء المخصصة الصديقة للمستخدم (NFR-10)
handler403 = 'rooms.views.error_403'
handler404 = 'rooms.views.error_404'
handler500 = 'rooms.views.error_500'

# تقديم ملفات الميديا والستاتيك أثناء التطوير
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
