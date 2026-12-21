from datetime import datetime, timedelta
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone

from accounts.models import User
from accounts.decorators import role_required
from reservations.models import Reservation
from .models import Service, Charge, Invoice
from .services import PaymentError, sync_invoice_for_reservation, record_payment_atomic


@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def add_charge_view(request, reservation_no):
    """إضافة رسوم إضافية على الحجز (غسيل، ميني بار، خروج متأخر...) (FR-37)"""
    reservation = get_object_or_404(Reservation, reservation_no=reservation_no)
    services = Service.objects.filter(is_active=True)

    if reservation.status not in (Reservation.STATUS_CONFIRMED, Reservation.STATUS_CHECKED_IN):
        messages.error(request, 'Extra charges can only be added to confirmed or checked-in reservations.')
        return redirect('staff_reservation_detail', reservation_no=reservation.reservation_no)

    if request.method == 'POST':
        service_id = request.POST.get('service_id')
        description = request.POST.get('description', '').strip()
        try:
            quantity = int(request.POST.get('quantity', '1'))
        except ValueError:
            quantity = 0
        unit_price_str = request.POST.get('unit_price', '').strip()

        service_obj = None
        if service_id and service_id.isdigit():
            service_obj = Service.objects.filter(id=int(service_id), is_active=True).first()
            if service_obj and not description:
                description = service_obj.name
            if service_obj and not unit_price_str:
                unit_price_str = str(service_obj.default_price)

        try:
            unit_price = Decimal(unit_price_str)
        except Exception:
            unit_price = Decimal('0.00')

        if not description or quantity < 1 or unit_price <= Decimal('0.00'):
            messages.error(request, 'Please provide a valid description, quantity (>= 1), and positive price.')
        else:
            Charge.objects.create(
                reservation=reservation,
                service=service_obj,
                description=description,
                quantity=quantity,
                unit_price=unit_price,
                added_by=request.user,
            )
            sync_invoice_for_reservation(reservation)
            messages.success(request, f'Added charge "{description}" to {reservation.reservation_no}.')
            return redirect('staff_reservation_detail', reservation_no=reservation.reservation_no)

    return render(request, 'billing/add_charge.html', {
        'reservation': reservation,
        'services': services,
    })


@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def invoice_list_view(request):
    """قائمة الفواتير للريسبشن والأدمن"""
    status_filter = request.GET.get('status', '')
    invoices = Invoice.objects.select_related('reservation', 'reservation__guest', 'reservation__room').order_by('-id')
    if status_filter in (Invoice.STATUS_OPEN, Invoice.STATUS_PAID):
        invoices = invoices.filter(status=status_filter)
    return render(request, 'billing/invoice_list.html', {
        'invoices': invoices[:100],
        'status_filter': status_filter,
    })


@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def invoice_detail_view(request, invoice_no):
    """عرض الفاتورة القابلة للطباعة وتسجيل المدفوعات كاش أو كارت محاكاة (FR-43, FR-46, FR-47, FR-49)"""
    invoice = get_object_or_404(
        Invoice.objects.select_related('reservation', 'reservation__guest', 'reservation__room', 'reservation__room__room_type'),
        invoice_no=invoice_no,
    )
    # تحديث الحسابات قبل العرض لضمان مطابقة أي رسوم إضافية
    invoice = sync_invoice_for_reservation(invoice.reservation)

    if request.method == 'POST':
        amount_str = request.POST.get('amount', '0')
        method = request.POST.get('method', 'cash')
        reference = request.POST.get('reference', '')

        if method not in ('cash', 'card'):
            messages.error(request, 'Invalid payment method.')
        else:
            try:
                record_payment_atomic(
                    invoice=invoice,
                    amount=amount_str,
                    method=method,
                    reference=reference,
                    received_by=request.user,
                )
                messages.success(request, f'Payment of {amount_str} EGP ({method}) recorded.')
                return redirect('invoice_detail', invoice_no=invoice.invoice_no)
            except (PaymentError, Exception) as exc:
                messages.error(request, str(exc))

    charges = invoice.reservation.charges.all()
    payments = invoice.payments.select_related('received_by').all()
    return render(request, 'billing/invoice_detail.html', {
        'invoice': invoice,
        'reservation': invoice.reservation,
        'charges': charges,
        'payments': payments,
    })


@role_required(User.ROLE_ADMIN)
def revenue_report_view(request):
    """تقرير الإيرادات اليومي لفترة محددة مع رسم بياني Chart.js (FR-51)"""
    today = timezone.localdate()
    default_start = today - timedelta(days=14)
    start_str = request.GET.get('start_date', default_start.isoformat())
    end_str = request.GET.get('end_date', today.isoformat())

    try:
        start_date = datetime.strptime(start_str, '%Y-%m-%d').date()
    except ValueError:
        start_date = default_start
    try:
        end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
    except ValueError:
        end_date = today

    invoices = Invoice.objects.filter(
        issue_date__gte=start_date,
        issue_date__lte=end_date,
    )

    daily_rows = (
        invoices.values('issue_date')
        .annotate(
            room_revenue=Sum('room_total'),
            extra_revenue=Sum('extra_total'),
            service_revenue=Sum('service_charge'),
            tax_revenue=Sum('tax'),
            grand_total=Sum('total'),
        )
        .order_by('issue_date')
    )

    totals = invoices.aggregate(
        room_revenue=Sum('room_total'),
        extra_revenue=Sum('extra_total'),
        service_revenue=Sum('service_charge'),
        tax_revenue=Sum('tax'),
        grand_total=Sum('total'),
    )

    chart_labels = [row['issue_date'].strftime('%d/%m/%Y') for row in daily_rows]
    chart_values = [float(row['grand_total'] or 0) for row in daily_rows]

    return render(request, 'billing/revenue_report.html', {
        'start_date': start_date.isoformat(),
        'end_date': end_date.isoformat(),
        'daily_rows': daily_rows,
        'totals': totals,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
    })
