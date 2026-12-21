from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):
    """مدير إنشاء المستخدمين والأدمن في النظام"""

    def create_user(self, email, full_name, phone='', password=None, role='guest', **extra_fields):
        # بنتأكد إن الإيميل موجود وبنعمله normalize
        if not email:
            raise ValueError('البريد الإلكتروني مطلوب لإنشاء الحساب')
        email = self.normalize_email(email).lower()
        user = self.model(
            email=email,
            full_name=full_name,
            phone=phone,
            role=role,
            **extra_fields,
        )
        # تشفير الباسورد بخوارزمية Django الآمنة (PBKDF2)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, full_name='Hotel Admin', phone='01000000000', password=None, **extra_fields):
        # إنشاء حساب أدمن كامل الصلاحيات
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(
            email=email,
            full_name=full_name,
            phone=phone,
            password=password,
            role='admin',
            status='active',
            **extra_fields,
        )


class User(AbstractBaseUser, PermissionsMixin):
    """جدول المستخدمين الموحد: نزيل (Guest) أو موظف استقبال (Receptionist) أو مدير (Admin)"""

    ROLE_GUEST = 'guest'
    ROLE_RECEPTIONIST = 'receptionist'
    ROLE_ADMIN = 'admin'
    ROLE_CHOICES = [
        (ROLE_GUEST, 'Guest'),
        (ROLE_RECEPTIONIST, 'Receptionist'),
        (ROLE_ADMIN, 'Admin'),
    ]

    STATUS_ACTIVE = 'active'
    STATUS_DISABLED = 'disabled'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_DISABLED, 'Disabled'),
    ]

    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True, db_index=True)  # الإيميل فريد وبنعمل عليه فهرس لتسريع تسجيل الدخول
    phone = models.CharField(max_length=30, blank=True, default='')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_GUEST)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        db_table = 'hms_user'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    @property
    def is_enabled(self):
        # الحساب شغال لو حالته active و is_active صح
        return self.status == self.STATUS_ACTIVE and self.is_active

    @property
    def is_guest(self):
        return self.role == self.ROLE_GUEST

    @property
    def is_receptionist(self):
        return self.role == self.ROLE_RECEPTIONIST

    @property
    def is_admin_role(self):
        return self.role == self.ROLE_ADMIN


class Guest(models.Model):
    """سجل بيانات النزيل (ممكن يكون مرتبط بحساب أو بدون حساب في حالة الحجز المباشر Walk-in)"""

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='guest_profile',
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, db_index=True)
    email = models.EmailField(blank=True, default='')
    id_number = models.CharField(max_length=50, blank=True, default='')  # رقم البطاقة أو جواز السفر (BR-14)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'hms_guest'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} ({self.phone})"
