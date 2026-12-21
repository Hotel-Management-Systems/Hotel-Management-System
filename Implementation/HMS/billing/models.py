from decimal import Decimal
from django.db import models
from django.db.models import Sum
from django.conf import settings
from reservations.models import Reservation


class Service(models.Model):
    """الخدمات الإضافية المتاحة في الفندق (غسيل، ميني بار، خروج متأخر...)"""

    name = models.CharField(max_length=100, unique=True)
    default_price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'hms_service'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.default_price} EGP)"


class Charge(models.Model):
    """الرسوم الإضافية المسجلة على الحجز أثناء إقامة النزيل (FR-37)"""

    reservation = models.ForeignKey(Reservation, on_delete=models.PROTECT, related_name='charges')
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True, related_name='charges')
    description = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='added_charges',
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'hms_charge'
        ordering = ['added_at']

    @property
    def line_total(self):
        # إجمالي البند = الكمية × سعر الوحدة
        return (self.unit_price * self.quantity).quantize(Decimal('0.01'))

    def __str__(self):
        return f"{self.description} x{self.quantity} ({self.line_total} EGP)"


class Invoice(models.Model):
    """الفاتورة: فاتورة واحدة لكل حجز برقم فريد وحساب الضريبة والخدمة (FR-43, BR-9)"""

    STATUS_OPEN = 'open'
    STATUS_PAID = 'paid'
    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_PAID, 'Paid'),
    ]

    invoice_no = models.CharField(max_length=30, unique=True)
    reservation = models.OneToOneField(Reservation, on_delete=models.PROTECT, related_name='invoice')
    issue_date = models.DateField(auto_now_add=True)
    room_total = models.DecimalField(max_digits=10, decimal_places=2)
    extra_total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    service_charge = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)

    class Meta:
        db_table = 'hms_invoice'
        ordering = ['-issue_date', '-id']

    @property
    def paid_amount(self):
        # مجموع المدفوعات المسجلة على الفاتورة
        agg = self.payments.aggregate(total_paid=Sum('amount'))
        return (agg['total_paid'] or Decimal('0.00')).quantize(Decimal('0.01'))

    @property
    def balance(self):
        # المتبقي على النزيل = إجمالي الفاتورة - المدفوع
        rem = self.total - self.paid_amount
        return max(rem, Decimal('0.00')).quantize(Decimal('0.01'))

    def __str__(self):
        return f"{self.invoice_no} - {self.total} EGP ({self.get_status_display()})"


class Payment(models.Model):
    """سجل المدفوعات (كاش أو كارت محاكاة بدون حفظ أي بيانات كارت سرية FR-49)"""

    METHOD_CASH = 'cash'
    METHOD_CARD = 'card'
    METHOD_CHOICES = [
        (METHOD_CASH, 'Cash'),
        (METHOD_CARD, 'Card'),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default=METHOD_CASH)
    reference = models.CharField(max_length=100, blank=True, default='')  # رقم إيصال أو مرجع العملية فقط
    paid_at = models.DateTimeField(auto_now_add=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_payments',
    )

    class Meta:
        db_table = 'hms_payment'
        ordering = ['-paid_at']

    def __str__(self):
        return f"{self.amount} EGP ({self.get_method_display()}) - {self.invoice.invoice_no}"
