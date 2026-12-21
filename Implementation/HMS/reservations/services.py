import uuid
from datetime import datetime, timedelta, time
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from rooms.models import Room, RoomType, Setting
from .models import Reservation


class RoomUnavailableError(Exception):
    """استثناء بيحصل لما الغرفة تتحجز في نفس اللحظة من مستخدم تاني (FR-32)"""
    pass


def validate_stay_dates(check_in, check_out, guests, max_capacity=None):
    """التحقق من صحة تواريخ الإقامة وعدد النزلاء (BR-1, BR-4, BR-5, FR-22)"""
    errors = {}
    today = timezone.localdate()

    if not check_in:
        errors['check_in'] = 'Check-in date is required.'
    elif check_in < today:
        errors['check_in'] = 'Check-in date cannot be in the past.'

    if not check_out:
        errors['check_out'] = 'Check-out date is required.'
    elif check_in and check_out <= check_in:
        errors['check_out'] = 'Check-out date must be after check-in date.'

    nights = 0
    if check_in and check_out and check_out > check_in:
        nights = (check_out - check_in).days
        if nights > 30:
            errors['check_out'] = 'Maximum stay is 30 nights per reservation.'

    if guests is None or guests < 1:
        errors['guests'] = 'At least 1 guest is required.'
    elif max_capacity is not None and guests > max_capacity:
        errors['guests'] = f'Maximum capacity for this room type is {max_capacity} guest(s).'

    return errors, nights


def get_available_rooms_for_dates(check_in, check_out, room_type=None, lock=False):
    """إرجاع الغرف المتاحة فعلياً في الفترة المطلوبة بدون أي تداخل أو صيانة (BR-3, FR-21)"""
    qs = Room.objects.filter(
        is_active=True,
        room_type__is_active=True,
    ).exclude(status=Room.STATUS_MAINTENANCE)

    if room_type is not None:
        qs = qs.filter(room_type=room_type)

    if lock:
        qs = qs.select_for_update()

    # استبعاد أي غرفة عندها حجز مؤكد أو مقيم حالياً يتداخل مع الفترة الجديدة:
    # التداخل بيحصل لما: new_check_in < existing_check_out AND new_check_out > existing_check_in
    overlapping_room_ids = Reservation.objects.filter(
        status__in=[Reservation.STATUS_CONFIRMED, Reservation.STATUS_CHECKED_IN],
        check_in__lt=check_out,
        check_out__gt=check_in,
    ).values_list('room_id', flat=True)

    return qs.exclude(id__in=overlapping_room_ids).select_related('room_type').order_by('room_number')


def find_nearest_available_dates(check_in, nights, guests, room_type=None, search_days=30):
    """لو مفيش غرف متاحة في التاريخ المطلوب، بندور على أقرب تواريخ متاحة (UC7)"""
    if not check_in or nights < 1:
        return None
    for offset in range(1, search_days + 1):
        cand_in = check_in + timedelta(days=offset)
        cand_out = cand_in + timedelta(days=nights)
        qs = get_available_rooms_for_dates(cand_in, cand_out, room_type=room_type)
        if qs.filter(room_type__capacity__gte=guests).exists():
            return (cand_in, cand_out)
    return None


def calculate_price_breakdown(price_per_night, nights, extra_total=Decimal('0.00')):
    """حساب تفصيلي للسعر والخدمة والضريبة بالجنيه المصري (BR-9, FR-23)"""
    service_pct = Setting.get_decimal('service_percent', '12.00')
    tax_pct = Setting.get_decimal('tax_percent', '14.00')

    room_total = (Decimal(price_per_night) * int(nights)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    extra_total = Decimal(extra_total).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    subtotal = (room_total + extra_total).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    service_charge = (subtotal * service_pct / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    tax = ((subtotal + service_charge) * tax_pct / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    total = (subtotal + service_charge + tax).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    return {
        'nights': nights,
        'price_per_night': Decimal(price_per_night).quantize(Decimal('0.01')),
        'room_total': room_total,
        'extra_total': extra_total,
        'subtotal': subtotal,
        'service_percent': service_pct,
        'service_charge': service_charge,
        'tax_percent': tax_pct,
        'tax': tax,
        'total': total,
    }


def calculate_cancellation_fee(reservation, now=None):
    """حساب غرامة الإلغاء: مجاني قبل 24 ساعة من 2:00 PM يوم الدخول، وبعدها ليلة واحدة (BR-7)"""
    if now is None:
        now = timezone.now()

    ci_time_str = Setting.get_value('check_in_time', '14:00')
    try:
        parts = ci_time_str.split(':')
        ci_time = time(int(parts[0]), int(parts[1]))
    except Exception:
        ci_time = time(14, 0)

    window_hours = Setting.get_int('cancellation_hours', 24)
    check_in_dt = timezone.make_aware(datetime.combine(reservation.check_in, ci_time))
    deadline = check_in_dt - timedelta(hours=window_hours)

    if now <= deadline:
        return Decimal('0.00')
    return reservation.price_per_night.quantize(Decimal('0.01'))


def create_reservation_atomic(guest, room_type, check_in, check_out, num_guests, source='online', created_by=None):
    """إنشاء الحجز داخل Transaction مع قفل الصفوف لمنع الحجز المزدوج نهائياً (FR-32, NFR-9)"""
    with transaction.atomic():
        # قفل الغرف المتاحة من النوع المطلوب وإعادة فحص التداخل
        free_rooms = list(get_available_rooms_for_dates(check_in, check_out, room_type=room_type, lock=True))
        if not free_rooms:
            raise RoomUnavailableError('Room no longer available for the selected dates. Please choose another option.')

        chosen_room = free_rooms[0]
        res_no = f"RES-{timezone.localdate().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        reservation = Reservation.objects.create(
            reservation_no=res_no,
            guest=guest,
            room=chosen_room,
            check_in=check_in,
            check_out=check_out,
            num_guests=num_guests,
            price_per_night=room_type.base_price,  # لقطة السعر وقت الحجز (BR-8)
            status=Reservation.STATUS_CONFIRMED,
            source=source,
            created_by=created_by,
        )
        return reservation
