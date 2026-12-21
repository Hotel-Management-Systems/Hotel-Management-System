from decimal import Decimal
from django.db import models
from django.db.models import Q, F
from django.conf import settings
from accounts.models import Guest
from rooms.models import Room


class Reservation(models.Model):
    """جدول الحجوزات: يربط النزيل بالغرفة ويحفظ لقطة السعر وقت الحجز (BR-8)"""

    STATUS_CONFIRMED = 'confirmed'
    STATUS_CHECKED_IN = 'checked_in'
    STATUS_CHECKED_OUT = 'checked_out'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_CHECKED_IN, 'Checked-in'),
        (STATUS_CHECKED_OUT, 'Checked-out'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    SOURCE_ONLINE = 'online'
    SOURCE_WALK_IN = 'walk_in'
    SOURCE_CHOICES = [
        (SOURCE_ONLINE, 'Online'),
        (SOURCE_WALK_IN, 'Walk-in'),
    ]

    reservation_no = models.CharField(max_length=30, unique=True)
    guest = models.ForeignKey(Guest, on_delete=models.PROTECT, related_name='reservations')
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name='reservations')
    check_in = models.DateField()
    check_out = models.DateField()
    num_guests = models.PositiveIntegerField(default=1)
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)  # نسخة من السعر وقت الحجز (BR-8)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_CONFIRMED)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_ONLINE)
    actual_check_in = models.DateTimeField(null=True, blank=True)
    actual_check_out = models.DateTimeField(null=True, blank=True)
    cancel_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_reservations',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        db_table = 'hms_reservation'
        ordering = ['-created_at']
        # فهارس لتحسين سرعة البحث عن الغرف المتاحة وتقارير الإشغال (NFR-7, NFR-28)
        indexes = [
            models.Index(fields=['room', 'check_in', 'check_out'], name='idx_res_room_dates'),
            models.Index(fields=['status'], name='idx_res_status'),
            models.Index(fields=['guest'], name='idx_res_guest'),
        ]
        # قيد قاعدة بيانات يضمن إن تاريخ الخروج دايماً بعد تاريخ الدخول
        constraints = [
            models.CheckConstraint(
                condition=Q(check_out__gt=F('check_in')),
                name='chk_reservation_checkout_after_checkin',
            ),
        ]

    def __str__(self):
        return f"{self.reservation_no} - {self.guest.full_name} ({self.get_status_display()})"

    @property
    def nights(self):
        # عدد الليالي = تاريخ الخروج - تاريخ الدخول (BR-1)
        return (self.check_out - self.check_in).days

    @property
    def room_subtotal(self):
        # إجمالي الغرفة = عدد الليالي × سعر الليلة وقت الحجز
        return (self.price_per_night * self.nights).quantize(Decimal('0.01'))
