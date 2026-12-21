import os
from django.core.wsgi import get_wsgi_application

# تحديد إعدادات المشروع لخادم WSGI
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'HMS.settings')
application = get_wsgi_application()
