import os
from django.core.asgi import get_asgi_application

# تحديد إعدادات المشروع لخادم ASGI
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'HMS.settings')
application = get_asgi_application()
