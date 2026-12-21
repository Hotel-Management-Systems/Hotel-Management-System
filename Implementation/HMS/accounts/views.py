from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db import transaction
from django.utils.http import url_has_allowed_host_and_scheme

from .models import User, Guest
from .forms import GuestRegisterForm, LoginForm, StaffForm, StaffPasswordResetForm
from .decorators import role_required


def _safe_next_url(request):
    """نتأكد إن رابط العودة next آمن وداخل نفس الموقع"""
    nxt = request.POST.get('next') or request.GET.get('next') or ''
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return ''


def register_view(request):
    """تسجيل حساب نزيل جديد (UC4, FR-6, FR-7)"""
    if request.user.is_authenticated:
        return redirect('home')

    next_url = _safe_next_url(request)
    form = GuestRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            # إنشاء حساب النزيل + سجل Guest مرتبط به
            user = User.objects.create_user(
                email=form.cleaned_data['email'],
                full_name=form.cleaned_data['full_name'],
                phone=form.cleaned_data['phone'],
                password=form.cleaned_data['password'],
                role=User.ROLE_GUEST,
                status=User.STATUS_ACTIVE,
            )
            Guest.objects.create(
                user=user,
                full_name=user.full_name,
                phone=user.phone,
                email=user.email,
            )
        messages.success(request, 'Account created successfully! Please sign in to continue.')
        login_url = redirect('login_page').url
        if next_url:
            return redirect(f'{login_url}?next={next_url}')
        return redirect('login_page')

    return render(request, 'accounts/register.html', {'form': form, 'next': next_url})


def login_view(request):
    """تسجيل الدخول الموحد لكل الأدوار (UC5, FR-8)"""
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    next_url = _safe_next_url(request)
    form = LoginForm(request.POST or None)
    generic_error = None

    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data['email'].strip().lower()
        password = form.cleaned_data['password']
        existing = User.objects.filter(email=email).first()

        # لو الحساب معطل نرفض الدخول برسالة واضحة للتواصل مع الفندق (UC5)
        if existing and not existing.is_enabled:
            if existing.check_password(password):
                generic_error = 'Your account is disabled. Please contact the hotel administration.'
            else:
                generic_error = 'Invalid email or password.'
        else:
            user = authenticate(request, email=email, password=password)
            if user is not None and user.is_enabled:
                login(request, user)
                # تجديد مفتاح الجلسة للأمان (NFR-15)
                request.session.cycle_key()
                messages.success(request, f'Welcome back, {user.full_name}.')
                if next_url and user.role == User.ROLE_GUEST:
                    return redirect(next_url)
                return _redirect_by_role(user)
            else:
                # رسالة عامة لا تكشف أي حقل هو الخطأ (UC5)
                generic_error = 'Invalid email or password.'

    return render(
        request,
        'accounts/login.html',
        {'form': form, 'generic_error': generic_error, 'next': next_url},
    )


def _redirect_by_role(user):
    """توجيه كل مستخدم للصفحة الرئيسية لدوره"""
    if user.role == User.ROLE_ADMIN:
        return redirect('admin_dashboard')
    if user.role == User.ROLE_RECEPTIONIST:
        return redirect('reception_dashboard')
    return redirect('home')


def logout_view(request):
    """تسجيل الخروج وإنهاء الجلسة بأمان عبر POST"""
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been logged out.')
    return redirect('home')


@role_required(User.ROLE_ADMIN)
def staff_list_view(request):
    """قائمة حسابات الموظفين (Receptionist / Admin) لإدارتها من الأدمن (FR-14)"""
    staff_members = User.objects.filter(role__in=[User.ROLE_RECEPTIONIST, User.ROLE_ADMIN]).order_by('role', 'full_name')
    return render(request, 'accounts/staff_list.html', {'staff_members': staff_members})


@role_required(User.ROLE_ADMIN)
def staff_create_view(request):
    """إضافة موظف استقبال أو أدمن جديد (FR-14)"""
    form = StaffForm(request.POST or None, is_create=True)
    if request.method == 'POST' and form.is_valid():
        user = User.objects.create_user(
            email=form.cleaned_data['email'],
            full_name=form.cleaned_data['full_name'],
            phone=form.cleaned_data['phone'],
            password=form.cleaned_data['password'],
            role=form.cleaned_data['role'],
            status=form.cleaned_data['status'],
            is_staff=(form.cleaned_data['role'] == User.ROLE_ADMIN),
        )
        messages.success(request, f'Staff account for {user.full_name} created.')
        return redirect('admin_staff')
    return render(request, 'accounts/staff_form.html', {'form': form, 'page_title': 'Add Staff Member'})


@role_required(User.ROLE_ADMIN)
def staff_edit_view(request, user_id):
    """تعديل بيانات موظف (FR-14)"""
    staff = get_object_or_404(User, id=user_id, role__in=[User.ROLE_RECEPTIONIST, User.ROLE_ADMIN])
    form = StaffForm(request.POST or None, instance=staff, is_create=False)
    if request.method == 'POST' and form.is_valid():
        updated = form.save(commit=False)
        updated.is_staff = (updated.role == User.ROLE_ADMIN)
        updated.is_active = (updated.status == User.STATUS_ACTIVE)
        if form.cleaned_data.get('password'):
            updated.set_password(form.cleaned_data['password'])
        updated.save()
        messages.success(request, f'{updated.full_name} updated successfully.')
        return redirect('admin_staff')
    return render(request, 'accounts/staff_form.html', {'form': form, 'page_title': f'Edit {staff.full_name}', 'staff': staff})


@role_required(User.ROLE_ADMIN)
def staff_toggle_status_view(request, user_id):
    """تفعيل أو تعطيل حساب موظف بدون حذف فعلي (FR-14, BR-13)"""
    if request.method == 'POST':
        staff = get_object_or_404(User, id=user_id, role__in=[User.ROLE_RECEPTIONIST, User.ROLE_ADMIN])
        if staff.id == request.user.id:
            messages.error(request, 'You cannot disable your own active admin account.')
            return redirect('admin_staff')
        if staff.status == User.STATUS_ACTIVE:
            staff.status = User.STATUS_DISABLED
            staff.is_active = False
            messages.warning(request, f'{staff.full_name} has been disabled.')
        else:
            staff.status = User.STATUS_ACTIVE
            staff.is_active = True
            messages.success(request, f'{staff.full_name} has been enabled.')
        staff.save(update_fields=['status', 'is_active'])
    return redirect('admin_staff')


@role_required(User.ROLE_ADMIN)
def staff_reset_password_view(request, user_id):
    """إعادة تعيين كلمة مرور الموظف من الأدمن (FR-14)"""
    staff = get_object_or_404(User, id=user_id, role__in=[User.ROLE_RECEPTIONIST, User.ROLE_ADMIN])
    form = StaffPasswordResetForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        staff.set_password(form.cleaned_data['new_password'])
        staff.save(update_fields=['password'])
        messages.success(request, f'Password reset for {staff.full_name}.')
        return redirect('admin_staff')
    return render(request, 'accounts/staff_reset_password.html', {'form': form, 'staff': staff})
