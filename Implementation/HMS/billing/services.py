import uuid
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from reservations.services import calculate_price_breakdown
from .models import Invoice, Payment


class PaymentError(Exception):
    """استثناء بيحصل لو مبلغ الدفع غير صحيح أو أكبر من المتبقي (FR-46)"""
    pass


def sync_invoice_for_reservation(reservation):
    """إنشاء أو تحديث الفاتورة الوحيدة للحجز وحساب الضريبة والخدمة (FR-43, BR-9)"""
    extra_agg = reservation.charges.aggregate(total_extra=Sum('unit_price'))
    # نحسب إجمالي الإضافات بدقة: مجموع (الكمية × سعر الوحدة)
    extra_total = sum((c.line_total for c in reservation.charges.all()), Decimal('0.00'))
    breakdown = calculate_price_breakdown(
        reservation.price_per_night,
        reservation.nights,
        extra_total=extra_total,
    )

    with transaction.atomic():
        invoice = getattr(reservation, 'invoice', None)
        if invoice is None:
            inv_no = f"INV-{timezone.localdate().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
            invoice = Invoice.objects.create(
                invoice_no=inv_no,
                reservation=reservation,
                room_total=breakdown['room_total'],
                extra_total=breakdown['extra_total'],
                service_charge=breakdown['service_charge'],
                tax=breakdown['tax'],
                total=breakdown['total'],
                status=Invoice.STATUS_OPEN,
            )
        else:
            invoice.room_total = breakdown['room_total']
            invoice.extra_total = breakdown['extra_total']
            invoice.service_charge = breakdown['service_charge']
            invoice.tax = breakdown['tax']
            invoice.total = breakdown['total']
            invoice.status = Invoice.STATUS_PAID if invoice.balance == Decimal('0.00') else Invoice.STATUS_OPEN
            invoice.save()

    return invoice


def record_payment_atomic(invoice, amount, method, reference='', received_by=None):
    """تسجيل دفعة مالية داخل Transaction والتحقق إنها لا تتجاوز الرصيد المتبقي (FR-46, FR-49, NFR-9)"""
    amount = Decimal(amount).quantize(Decimal('0.01'))
    if amount <= Decimal('0.00'):
        raise PaymentError('Payment amount must be greater than 0.00 EGP.')

    with transaction.atomic():
        locked_invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
        current_balance = locked_invoice.balance
        if amount > current_balance:
            raise PaymentError(f'Payment amount ({amount} EGP) exceeds remaining balance ({current_balance} EGP).')

        # بنسجل المرجع وطريقة الدفع بس وممنوع نهائياً تخزين رقم كارت أو CVV (FR-49)
        payment = Payment.objects.create(
            invoice=locked_invoice,
            amount=amount,
            method=method,
            reference=(reference or '').strip()[:100],
            received_by=received_by,
        )

        if locked_invoice.balance == Decimal('0.00'):
            locked_invoice.status = Invoice.STATUS_PAID
            locked_invoice.save(update_fields=['status'])

        return payment
