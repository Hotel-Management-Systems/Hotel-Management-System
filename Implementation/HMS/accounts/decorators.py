from functools import wraps
from django.shortcuts import redirect, render
from django.contrib.auth.views import redirect_to_login


def role_required(*allowed_roles):
    """ديكوريتور بيتأكد إن المستخدم مسجل دخول ودوره مسموح، ولو مش مسموح يرجع 403 (FR-12)"""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            # لو مش مسجل دخول، نحوله لصفحة اللوجين مع حفظ الرابط اللي كان رايحه
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            # لو حسابه متعطل أو دوره مش في الأدوار المسموحة، نرجع صفحة 403
            if not request.user.is_enabled or request.user.role not in allowed_roles:
                return render(request, 'errors/403.html', status=403)
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
