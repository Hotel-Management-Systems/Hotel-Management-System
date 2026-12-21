import re
from django import forms
from django.core.exceptions import ValidationError
from .models import User


def validate_hms_password(password: str):
    """التحقق من شروط الباسورد حسب FR-6: على الأقل 8 حروف وفيها حرف ورقم"""
    if len(password) < 8:
        raise ValidationError('Password must be at least 8 characters long.')
    if not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
        raise ValidationError('Password must contain at least one letter and one digit.')


class GuestRegisterForm(forms.Form):
    """فورم تسجيل نزيل جديد مع التحقق من الإيميل الفريد وقوة الباسورد"""

    full_name = forms.CharField(max_length=150, label='Full Name')
    email = forms.EmailField(label='Email Address')
    phone = forms.CharField(max_length=30, label='Phone Number')
    password = forms.CharField(widget=forms.PasswordInput, label='Password')
    confirm_password = forms.CharField(widget=forms.PasswordInput, label='Confirm Password')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        # منع تكرار الإيميل (FR-7, TC-02)
        if User.objects.filter(email=email).exists():
            raise ValidationError('An account with this email already exists.')
        return email

    def clean_password(self):
        password = self.cleaned_data.get('password', '')
        validate_hms_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        pwd = cleaned.get('password')
        cpwd = cleaned.get('confirm_password')
        if pwd and cpwd and pwd != cpwd:
            self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned


class LoginForm(forms.Form):
    """فورم تسجيل الدخول بالإيميل والباسورد"""

    email = forms.EmailField(label='Email Address')
    password = forms.CharField(widget=forms.PasswordInput, label='Password')


class StaffForm(forms.ModelForm):
    """فورم إضافة أو تعديل موظف (Receptionist أو Admin) من لوحة الأدمن (FR-14)"""

    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Password',
        help_text='At least 8 characters with a letter and a digit (required when adding).',
    )

    class Meta:
        model = User
        fields = ['full_name', 'email', 'phone', 'role', 'status']

    def __init__(self, *args, **kwargs):
        self.is_create = kwargs.pop('is_create', False)
        super().__init__(*args, **kwargs)
        # الأدمن يضيف موظفين استقبال أو أدمن فقط
        self.fields['role'].choices = [
            (User.ROLE_RECEPTIONIST, 'Receptionist'),
            (User.ROLE_ADMIN, 'Admin'),
        ]
        if self.is_create:
            self.fields['password'].required = True

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = User.objects.filter(email=email)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('This email is already registered.')
        return email

    def clean_password(self):
        pwd = self.cleaned_data.get('password', '')
        if pwd:
            validate_hms_password(pwd)
        elif self.is_create:
            raise ValidationError('Password is required.')
        return pwd


class StaffPasswordResetForm(forms.Form):
    """فورم إعادة تعيين كلمة مرور موظف من الأدمن (FR-14)"""

    new_password = forms.CharField(widget=forms.PasswordInput, label='New Password')
    confirm_password = forms.CharField(widget=forms.PasswordInput, label='Confirm New Password')

    def clean_new_password(self):
        pwd = self.cleaned_data.get('new_password', '')
        validate_hms_password(pwd)
        return pwd

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('new_password') and cleaned.get('confirm_password'):
            if cleaned['new_password'] != cleaned['confirm_password']:
                self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned
