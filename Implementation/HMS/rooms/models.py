from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils.text import slugify


class Amenity(models.Model):
    """المميزات والخدمات المتاحة في الغرف (واي فاي، تكييف، إفطار...)"""

    name = models.CharField(max_length=100, unique=True)
    icon_class = models.CharField(max_length=80, default='fa-check-circle')  # أيقونة FontAwesome

    class Meta:
        db_table = 'hms_amenity'
        ordering = ['name']

    def __str__(self):
        return self.name


class RoomType(models.Model):
    """أنواع الغرف في الفندق (Single, Double, Suite...) حسب SRS 9.4"""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField()
    capacity = models.PositiveIntegerField(default=1)  # أقصى عدد نزلاء في الغرفة (BR-5)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)  # السعر الأساسي لليلة بالجنيه المصري
    amenities = models.ManyToManyField(Amenity, blank=True, related_name='room_types')
    is_active = models.BooleanField(default=True)  # مفيش حذف فعلي، بنعطل النوع بس (BR-13)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'hms_room_type'
        ordering = ['base_price']

    def save(self, *args, **kwargs):
        # بنعمل slug تلقائي من اسم الغرفة لو مش موجود
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.base_price} EGP)"

    @property
    def cover_image_url(self):
        # بنرجع صورة الغلاف أو أول صورة متاحة للنوع ده
        cover = self.images.filter(is_cover=True).first() or self.images.first()
        if cover:
            return cover.url
        return '/static/img/rooms/single-1.webp'


class RoomTypeImage(models.Model):
    """صور متعددة لكل نوع غرفة مع تحديد صورة الغلاف"""

    room_type = models.ForeignKey(RoomType, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='rooms/', blank=True, null=True)
    static_path = models.CharField(max_length=255, blank=True, default='')  # مسار الصورة المحلية في static/
    is_cover = models.BooleanField(default=False)
    alt_text = models.CharField(max_length=200, blank=True, default='')

    class Meta:
        db_table = 'hms_room_type_image'
        ordering = ['-is_cover', 'id']

    @property
    def url(self):
        # لو في صورة مرفوعة بنستخدمها، غير كده بنرجع الصورة المحلية من static
        if self.image:
            return self.image.url
        if self.static_path:
            path = self.static_path.lstrip('/')
            return f'/static/{path}'
        return '/static/img/rooms/single-1.webp'

    def __str__(self):
        return f"Image for {self.room_type.name} ({'Cover' if self.is_cover else 'Gallery'})"


class Room(models.Model):
    """الغرف الفعلية في الفندق برقم غرفة فريد وحالة الغرفة"""

    STATUS_AVAILABLE = 'available'
    STATUS_OCCUPIED = 'occupied'
    STATUS_MAINTENANCE = 'maintenance'
    STATUS_CHOICES = [
        (STATUS_AVAILABLE, 'Available'),
        (STATUS_OCCUPIED, 'Occupied'),
        (STATUS_MAINTENANCE, 'Under maintenance'),
    ]

    room_number = models.CharField(max_length=20, unique=True)
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name='rooms')
    floor = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_AVAILABLE)
    is_active = models.BooleanField(default=True)  # تعطيل الغرفة بدل حذفها (BR-13)

    class Meta:
        db_table = 'hms_room'
        ordering = ['room_number']

    def __str__(self):
        return f"Room {self.room_number} - {self.room_type.name}"


class Setting(models.Model):
    """إعدادات الفندق العامة: الضريبة، رسوم الخدمة، مواعيد الدخول والخروج، ونافذة الإلغاء"""

    setting_key = models.CharField(max_length=60, primary_key=True)
    setting_value = models.CharField(max_length=255)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_settings',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'hms_setting'

    def __str__(self):
        return f"{self.setting_key}: {self.setting_value}"

    @classmethod
    def get_value(cls, key, default=''):
        # بنجيب قيمة الإعداد بسهولة مع قيمة افتراضية لو مش موجود
        obj = cls.objects.filter(setting_key=key).first()
        return obj.setting_value if obj else str(default)

    @classmethod
    def get_decimal(cls, key, default='0.00'):
        try:
            return Decimal(cls.get_value(key, default))
        except Exception:
            return Decimal(str(default))

    @classmethod
    def get_int(cls, key, default=0):
        try:
            return int(float(cls.get_value(key, default)))
        except Exception:
            return int(default)
