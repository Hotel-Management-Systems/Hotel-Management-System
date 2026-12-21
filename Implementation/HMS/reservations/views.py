from datetime import datetime, date
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone

from accounts.models import User, Guest
from accounts.decorators import role_required
from rooms.models import RoomType, Room
from billing.models import Invoice, Payment
from billing.services import sync_invoice_for_reservation
from .models import Reservation
from .forms import WalkInGuestForm, CheckInForm
from .services import (
    RoomUnavailableError,
    validate_stay_dates,
    get_available_rooms_for_dates,
    find_nearest_available_dates,
    calculate_price_breakdown,
    calculate_cancellation_fee,
    create_reservation_atomic,
)


def _parse_date(val):
    """تحويل نص التاريخ YYYY-MM-DD لكائن date بأمان"""
    if not val:
        return None
    try:
        return datetime.strptime(val.strip(), '%Y-%m-%d').date()
    except ValueError:
        return None


def search_availability_view(request):
    """صفحة البحث عن الغرف المتاحة بالتواريخ والفلاتر والترتيب (UC7, FR-20..FR-22)"""
    today = timezone.localdate()
    ci_str = request.GET.get('check_in', '')
    co_str = request.GET.get('check_out', '')
    guests_str = request.GET.get('guests', '1')
    room_type_id = request.GET.get('room_type', '')
    max_price_str = request.GET.get('max_price', '')
    sort_by = request.GET.get('sort', 'price_asc')

    all_room_types = RoomType.objects.filter(is_active=True).order_by('base_price')
    errors = {}
    results = []
    nearest_dates = None
    nights = 0
    searched = bool(ci_str or co_str)

    check_in = _parse_date(ci_str)
    check_out = _parse_date(co_str)
    try:
        guests = int(guests_str)
    except ValueError:
        guests = 1

    if searched:
        errors, nights = validate_stay_dates(check_in, check_out, guests)
        if not errors:
            free_rooms = get_available_rooms_for_dates(check_in, check_out)
            rt_qs = all_room_types.filter(capacity__gte=guests).prefetch_related('images', 'amenities')

            if room_type_id and room_type_id.isdigit():
                rt_qs = rt_qs.filter(id=int(room_type_id))
            if max_price_str:
                try:
                    rt_qs = rt_qs.filter(base_price__lte=Decimal(max_price_str))
                except Exception:
                    pass

            if sort_by == 'price_desc':
                rt_qs = rt_qs.order_by('-base_price')
            else:
                rt_qs = rt_qs.order_by('base_price')

            # تجميع كارت واحد لكل نوع غرفة مع عدد الغرف المتاحة فعلياً
            total_free = 0
            for rt in rt_qs:
                avail_count = free_rooms.filter(room_type=rt).count()
                total_free += avail_count
                breakdown = calculate_price_breakdown(rt.base_price, nights)
                results.append({
                    'room_type': rt,
                    'available_count': avail_count,
                    'breakdown': breakdown,
                })

            if total_free == 0:
                nearest_dates = find_nearest_available_dates(check_in, nights, guests)

    return render(request, 'reservations/search.html', {
        'all_room_types': all_room_types,
        'results': results,
        'errors': errors,
        'searched': searched,
        'check_in': ci_str,
        'check_out': co_str,
        'guests': guests,
        'room_type_id': room_type_id,
        'max_price': max_price_str,
        'sort_by': sort_by,
        'nights': nights,
        'nearest_dates': nearest_dates,
        'today_iso': today.isoformat(),
    })


def book_confirm_view(request, slug):
    """صفحة ملخص السعر وتأكيد الحجز: لو زائر يتحول للوجين ويرجع لنفس الحجز (UC8, FR-23..FR-25, FR-32)"""
    room_type = get_object_or_404(RoomType.objects.prefetch_related('images', 'amenities'), slug=slug, is_active=True)

    # لو المستخدم زائر مش مسجل دخول، نحوله للوجين ويرجع لنفس الرابط بكل البيانات
    if not request.user.is_authenticated:
        messages.info(request, 'Please sign in or register to confirm your reservation.')
        return redirect_to_login(request.get_full_path())

    if request.user.role != User.ROLE_GUEST:
        return render(request, 'errors/403.html', status=403)

    ci_str = request.POST.get('check_in') or request.GET.get('check_in', '')
    co_str = request.POST.get('check_out') or request.GET.get('check_out', '')
    guests_str = request.POST.get('guests') or request.GET.get('guests', '1')

    check_in = _parse_date(ci_str)
    check_out = _parse_date(co_str)
    try:
        guests = int(guests_str)
    except ValueError:
        guests = 1

    errors, nights = validate_stay_dates(check_in, check_out, guests, max_capacity=room_type.capacity)
    if errors:
        for msg in errors.values():
            messages.error(request, msg)
        return redirect(f"/reservations/search/?check_in={ci_str}&check_out={co_str}&guests={guests}")

    breakdown = calculate_price_breakdown(room_type.base_price, nights)

    if request.method == 'POST':
        # التأكد من وجود سجل Guest للمستخدم
        guest, _ = Guest.objects.get_or_create(
            user=request.user,
            defaults={
                'full_name': request.user.full_name,
                'phone': request.user.phone,
                'email': request.user.email,
            },
        )
        try:
            reservation = create_reservation_atomic(
                guest=guest,
                room_type=room_type,
                check_in=check_in,
                check_out=check_out,
                num_guests=guests,
                source=Reservation.SOURCE_ONLINE,
                created_by=request.user,
            )
            messages.success(
                request,
                f'Reservation {reservation.reservation_no} confirmed! Room {reservation.room.room_number} is reserved for you.',
            )
            return redirect('my_reservations')
        except RoomUnavailableError as exc:
            # لو الغرفة اتاخدت في نفس اللحظة، نرجع النزيل لنتائج البحث المحدثة (FR-32, TC-11)
            messages.error(request, str(exc))
            return redirect(f"/reservations/search/?check_in={ci_str}&check_out={co_str}&guests={guests}")

    return render(request, 'reservations/book_confirm.html', {
        'room_type': room_type,
        'check_in': check_in,
        'check_out': check_out,
        'check_in_iso': ci_str,
        'check_out_iso': co_str,
        'guests': guests,
        'breakdown': breakdown,
    })


@role_required(User.ROLE_GUEST)
def my_reservations_view(request):
    """صفحة حجوزاتي للنزيل: قادمة، حالية، سابقة مع شارات الحالة (FR-27)"""
    guest = getattr(request.user, 'guest_profile', None)
    reservations = (
        Reservation.objects.filter(guest=guest)
        .select_related('room', 'room__room_type')
        .order_by('-check_in', '-created_at')
        if guest
        else Reservation.objects.none()
    )

    upcoming = [r for r in reservations if r.status == Reservation.STATUS_CONFIRMED]
    current = [r for r in reservations if r.status == Reservation.STATUS_CHECKED_IN]
    past = [r for r in reservations if r.status in (Reservation.STATUS_CHECKED_OUT, Reservation.STATUS_CANCELLED)]

    return render(request, 'reservations/my_reservations.html', {
        'upcoming': upcoming,
        'current': current,
        'past': past,
    })


@role_required(User.ROLE_GUEST)
def cancel_reservation_view(request, reservation_no):
    """إلغاء حجز مؤكد مع عرض غرامة الإلغاء قبل التأكيد (UC9, FR-28, BR-7)"""
    guest = getattr(request.user, 'guest_profile', None)
    reservation = get_object_or_404(
        Reservation.objects.select_related('room', 'room__room_type'),
        reservation_no=reservation_no,
        guest=guest,
    )

    if reservation.status != Reservation.STATUS_CONFIRMED:
        messages.error(request, 'Only confirmed reservations can be cancelled.')
        return redirect('my_reservations')

    fee = calculate_cancellation_fee(reservation)

    if request.method == 'POST':
        reservation.status = Reservation.STATUS_CANCELLED
        reservation.cancel_fee = fee
        reservation.cancelled_at = timezone.now()
        reservation.cancel_reason = request.POST.get('reason', 'Cancelled by guest').strip()[:255]
        reservation.save(update_fields=['status', 'cancel_fee', 'cancelled_at', 'cancel_reason'])
        if fee > Decimal('0.00'):
            messages.warning(request, f'Reservation {reservation.reservation_no} cancelled. Cancellation fee: {fee} EGP.')
        else:
            messages.success(request, f'Reservation {reservation.reservation_no} cancelled free of charge.')
        return redirect('my_reservations')

    return render(request, 'reservations/cancel_confirm.html', {
        'reservation': reservation,
        'cancel_fee': fee,
    })


# ==============================================================================
# شاشات موظف الاستقبال والأدمن (Front Desk & Dashboards)
# ==============================================================================

@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def reception_dashboard_view(request):
    """لوحة تحكم الاستقبال: وصول اليوم، مغادرة اليوم، النزلاء المقيمين، والغرف المتاحة (FR-41)"""
    today = timezone.localdate()
    arrivals = Reservation.objects.filter(
        check_in=today,
        status=Reservation.STATUS_CONFIRMED,
    ).select_related('guest', 'room', 'room__room_type').order_by('room__room_number')

    departures = Reservation.objects.filter(
        check_out=today,
        status=Reservation.STATUS_CHECKED_IN,
    ).select_related('guest', 'room', 'room__room_type').order_by('room__room_number')

    in_house = Reservation.objects.filter(
        status=Reservation.STATUS_CHECKED_IN,
    ).select_related('guest', 'room', 'room__room_type').order_by('room__room_number')

    available_rooms = Room.objects.filter(
        is_active=True,
        status=Room.STATUS_AVAILABLE,
    ).select_related('room_type').order_by('room_number')

    return render(request, 'reservations/reception_dashboard.html', {
        'today': today,
        'arrivals': arrivals,
        'departures': departures,
        'in_house': in_house,
        'available_rooms': available_rooms,
    })


@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def walk_in_booking_view(request):
    """حجز مباشر من الاستقبال لنزيل بدون حساب أو بربطه بنزيل موجود (UC10, FR-30, BR-14)"""
    today = timezone.localdate()
    room_types = RoomType.objects.filter(is_active=True).order_by('base_price')
    ci_str = request.POST.get('check_in') or request.GET.get('check_in', today.isoformat())
    co_str = request.POST.get('check_out') or request.GET.get('check_out', '')
    guests_str = request.POST.get('guests') or request.GET.get('guests', '1')
    rt_id = request.POST.get('room_type_id') or request.GET.get('room_type_id', '')
    search_guest_q = request.GET.get('guest_q', '').strip()

    matched_guests = []
    if search_guest_q:
        matched_guests = Guest.objects.filter(
            Q(full_name__icontains=search_guest_q) | Q(phone__icontains=search_guest_q)
        )[:10]

    guest_form = WalkInGuestForm(request.POST or None)
    errors = {}
    available_by_type = []

    check_in = _parse_date(ci_str)
    check_out = _parse_date(co_str)
    try:
        num_guests = int(guests_str)
    except ValueError:
        num_guests = 1

    if check_in and check_out:
        errors, nights = validate_stay_dates(check_in, check_out, num_guests)
        if not errors:
            free_rooms = get_available_rooms_for_dates(check_in, check_out)
            for rt in room_types.filter(capacity__gte=num_guests):
                cnt = free_rooms.filter(room_type=rt).count()
                if cnt > 0:
                    available_by_type.append({'room_type': rt, 'count': cnt})

    if request.method == 'POST' and not errors:
        existing_guest_id = request.POST.get('existing_guest_id', '').strip()
        selected_rt = get_object_or_404(RoomType, pk=rt_id, is_active=True)

        if num_guests > selected_rt.capacity:
            messages.error(request, f'Guest count exceeds capacity ({selected_rt.capacity}) for {selected_rt.name}.')
        else:
            guest_obj = None
            if existing_guest_id and existing_guest_id.isdigit():
                guest_obj = Guest.objects.filter(id=int(existing_guest_id)).first()
            elif guest_form.is_valid():
                guest_obj = Guest.objects.create(
                    full_name=guest_form.cleaned_data['full_name'],
                    phone=guest_form.cleaned_data['phone'],
                    id_number=guest_form.cleaned_data['id_number'],
                    email=guest_form.cleaned_data.get('email', ''),
                )

            if guest_obj:
                try:
                    res = create_reservation_atomic(
                        guest=guest_obj,
                        room_type=selected_rt,
                        check_in=check_in,
                        check_out=check_out,
                        num_guests=num_guests,
                        source=Reservation.SOURCE_WALK_IN,
                        created_by=request.user,
                    )
                    messages.success(request, f'Walk-in reservation {res.reservation_no} created (Room {res.room.room_number}).')
                    return redirect('staff_reservation_detail', reservation_no=res.reservation_no)
                except RoomUnavailableError as exc:
                    messages.error(request, str(exc))
            else:
                messages.error(request, 'Please select an existing guest or complete the guest details.')

    return render(request, 'reservations/walk_in.html', {
        'guest_form': guest_form,
        'matched_guests': matched_guests,
        'search_guest_q': search_guest_q,
        'check_in': ci_str,
        'check_out': co_str,
        'guests': num_guests,
        'available_by_type': available_by_type,
        'errors': errors,
        'today_iso': today.isoformat(),
    })


@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def reception_reservations_view(request):
    """بحث الحجوزات برقم الحجز أو اسم النزيل أو الموبايل أو التاريخ (FR-34)"""
    q = request.GET.get('q', '').strip()
    date_str = request.GET.get('date', '').strip()
    status_filter = request.GET.get('status', '').strip()

    qs = Reservation.objects.select_related('guest', 'room', 'room__room_type').order_by('-check_in', '-id')
    if q:
        qs = qs.filter(
            Q(reservation_no__icontains=q)
            | Q(guest__full_name__icontains=q)
            | Q(guest__phone__icontains=q)
            | Q(room__room_number__icontains=q)
        )
    if date_str:
        parsed = _parse_date(date_str)
        if parsed:
            qs = qs.filter(check_in__lte=parsed, check_out__gte=parsed)
    if status_filter:
        qs = qs.filter(status=status_filter)

    return render(request, 'reservations/reception_list.html', {
        'reservations': qs[:100],
        'q': q,
        'date_str': date_str,
        'status_filter': status_filter,
    })


@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def staff_reservation_detail_view(request, reservation_no):
    """تفاصيل الحجز للريسبشن والأدمن مع أزرار التشيك إن والإضافات والفاتورة والتشيك أوت"""
    reservation = get_object_or_404(
        Reservation.objects.select_related('guest', 'room', 'room__room_type'),
        reservation_no=reservation_no,
    )
    invoice = getattr(reservation, 'invoice', None)
    charges = reservation.charges.all()
    check_in_form = CheckInForm(initial={'id_number': reservation.guest.id_number})

    return render(request, 'reservations/staff_detail.html', {
        'reservation': reservation,
        'invoice': invoice,
        'charges': charges,
        'check_in_form': check_in_form,
        'today': timezone.localdate(),
    })


@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def check_in_view(request, reservation_no):
    """تنفيذ التشيك إن: يرفض لو قبل موعد الدخول أو الغرفة مشغولة/صيانة (FR-35, FR-36, BR-10, TC-14)"""
    if request.method != 'POST':
        return redirect('staff_reservation_detail', reservation_no=reservation_no)

    reservation = get_object_or_404(Reservation.objects.select_related('guest', 'room'), reservation_no=reservation_no)
    today = timezone.localdate()

    # التحقق من قاعدة BR-10
    if reservation.status != Reservation.STATUS_CONFIRMED:
        messages.error(request, 'Only confirmed reservations can be checked in.')
        return redirect('staff_reservation_detail', reservation_no=reservation_no)

    if today < reservation.check_in:
        messages.error(request, f'Early check-in refused: check-in is only allowed on or after {reservation.check_in.strftime("%d/%m/%Y")}.')
        return redirect('staff_reservation_detail', reservation_no=reservation_no)

    if reservation.room.status in (Room.STATUS_OCCUPIED, Room.STATUS_MAINTENANCE):
        messages.error(request, f'Room {reservation.room.room_number} is currently {reservation.room.get_status_display()}.')
        return redirect('staff_reservation_detail', reservation_no=reservation_no)

    form = CheckInForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'National ID or Passport number is required for check-in.')
        return redirect('staff_reservation_detail', reservation_no=reservation_no)

    with transaction.atomic():
        reservation.guest.id_number = form.cleaned_data['id_number']
        reservation.guest.save(update_fields=['id_number'])

        reservation.status = Reservation.STATUS_CHECKED_IN
        reservation.actual_check_in = timezone.now()
        reservation.save(update_fields=['status', 'actual_check_in'])

        reservation.room.status = Room.STATUS_OCCUPIED
        reservation.room.save(update_fields=['status'])

        # إنشاء الفاتورة المبدئية عند التشيك إن
        sync_invoice_for_reservation(reservation)

    messages.success(request, f'Guest {reservation.guest.full_name} checked in to Room {reservation.room.room_number}.')
    return redirect('staff_reservation_detail', reservation_no=reservation_no)


@role_required(User.ROLE_RECEPTIONIST, User.ROLE_ADMIN)
def check_out_view(request, reservation_no):
    """تنفيذ التشيك أوت: يرفض لو الفاتورة عليها رصيد متبقي > 0 (FR-38, BR-11, TC-15)"""
    if request.method != 'POST':
        return redirect('staff_reservation_detail', reservation_no=reservation_no)

    reservation = get_object_or_404(Reservation.objects.select_related('guest', 'room'), reservation_no=reservation_no)
    if reservation.status != Reservation.STATUS_CHECKED_IN:
        messages.error(request, 'Only checked-in reservations can be checked out.')
        return redirect('staff_reservation_detail', reservation_no=reservation_no)

    invoice = sync_invoice_for_reservation(reservation)
    if invoice.balance > Decimal('0.00'):
        messages.error(
            request,
            f'Check-out refused: remaining balance is {invoice.balance} EGP. Please settle the invoice first.',
        )
        return redirect('invoice_detail', invoice_no=invoice.invoice_no)

    with transaction.atomic():
        reservation.status = Reservation.STATUS_CHECKED_OUT
        reservation.actual_check_out = timezone.now()
        reservation.save(update_fields=['status', 'actual_check_out'])

        reservation.room.status = Room.STATUS_AVAILABLE
        reservation.room.save(update_fields=['status'])

    messages.success(request, f'Check-out completed for {reservation.guest.full_name}. Room {reservation.room.room_number} is now Available.')
    return redirect('reception_dashboard')


@role_required(User.ROLE_ADMIN)
def admin_dashboard_view(request):
    """لوحة تحكم المدير: نسبة الإشغال اليوم، الإيرادات، الوصول والمغادرة (FR-54)"""
    today = timezone.localdate()
    total_active_rooms = Room.objects.filter(is_active=True).exclude(status=Room.STATUS_MAINTENANCE).count()
    occupied_rooms = Room.objects.filter(is_active=True, status=Room.STATUS_OCCUPIED).count()
    occupancy_rate = round((occupied_rooms / total_active_rooms) * 100, 1) if total_active_rooms else 0

    arrivals_today = Reservation.objects.filter(check_in=today, status=Reservation.STATUS_CONFIRMED).count()
    departures_today = Reservation.objects.filter(check_out=today, status=Reservation.STATUS_CHECKED_IN).count()
    revenue_today = (
        Payment.objects.filter(paid_at__date=today).aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )
    total_revenue_month = (
        Payment.objects.filter(paid_at__year=today.year, paid_at__month=today.month).aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    recent_reservations = Reservation.objects.select_related('guest', 'room', 'room__room_type').order_by('-created_at')[:8]

    return render(request, 'reservations/admin_dashboard.html', {
        'today': today,
        'total_active_rooms': total_active_rooms,
        'occupied_rooms': occupied_rooms,
        'occupancy_rate': occupancy_rate,
        'arrivals_today': arrivals_today,
        'departures_today': departures_today,
        'revenue_today': revenue_today,
        'total_revenue_month': total_revenue_month,
        'recent_reservations': recent_reservations,
    })

