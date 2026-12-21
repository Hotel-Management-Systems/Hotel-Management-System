#!/usr/bin/env python
"""أداة سطر الأوامر الإدارية لمشروع Django (HMS)."""
import os
import sys


def main():
    # بنحدد ملف الإعدادات الافتراضي لمشروع HMS
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'HMS.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "مش لاقيين Django. اتأكد إنك مشغل البيئة الافتراضية (venv)."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
