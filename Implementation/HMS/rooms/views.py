from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Count, Q

from accounts.models import User
from accounts.decorators import role_required
from .models import RoomType, RoomTypeImage, Room, Setting
from .forms import RoomTypeForm, RoomForm, HotelSettingsForm


def error_403(request, exception=None):
    # صفحة رفض الوصول (403)
    return render(request, 'errors/403.html', status=403)


def error_404(request, exception=None):
    # صفحة غير موجودة (404)
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    # صفحة خطأ السيرفر (500)
    return render(request, 'errors/500.html', status=500)


def home_view(request):
    """الصفحة الرئيسية للفندق: سلايدر، شريط بحث زجاجي، أنواع الغرف، المرافق، وآراء النزلاء (FR-1, FR-2, FR-5)"""
    room_types = (
        RoomType.objects.filter(is_active=True)
        .prefetch_related('images', 'amenities')
        .annotate(active_rooms_count=Count('rooms', filter=Q(rooms__is_active=True, rooms__status=Room.STATUS_AVAILABLE)))
    )
    return render(request, 'rooms/home.html', {'room_types': room_types})


def about_view(request):
    """صفحة نبذة عن الفندق (FR-1)"""
    return render(request, 'rooms/about.html')


def rooms_list_view(request):
    """صفحة عرض كل أنواع الغرف والأجنحة (FR-2)"""
    room_types = RoomType.objects.filter(is_active=True).prefetch_related('images', 'amenities')
    return render(request, 'rooms/rooms_list.html', {'room_types': room_types})


def room_detail_view(request, slug):
    """صفحة تفاصيل نوع الغرفة مع معرض صور (6+ صور) ونافذة تكبير Lightbox (FR-2)"""
    room_type = get_object_or_404(RoomType.objects.prefetch_related('images', 'amenities'), slug=slug, is_active=True)
    return render(request, 'rooms/room_detail.html', {'room_type': room_type})


def contact_view(request):
    """صفحة تواصل معنا بالعنوان والتليفون والإيميل وساعات العمل والخريطة (FR-3)"""
    return render(request, 'rooms/contact.html')


@role_required(User.ROLE_ADMIN)
def admin_room_types_view(request):
    """إدارة أنواع الغرف للأدمن (FR-15)"""
    room_types = RoomType.objects.all().prefetch_related('images').annotate(
        total_rooms=Count('rooms')
    ).order_by('base_price')
    return render(request, 'rooms/admin_room_types.html', {'room_types': room_types})


@role_required(User.ROLE_ADMIN)
def admin_room_type_create_view(request):
    """إضافة نوع غرفة جديد (FR-15)"""
    form = RoomTypeForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        rt = form.save()
        if form.cleaned_data.get('cover_image'):
            RoomTypeImage.objects.create(
                room_type=rt,
                image=form.cleaned_data['cover_image'],
                is_cover=True,
                alt_text=rt.name,
            )
        messages.success(request, f'Room type "{rt.name}" created successfully.')
        return redirect('admin_room_types')
    return render(request, 'rooms/admin_room_type_form.html', {'form': form, 'page_title': 'Add Room Type'})


@role_required(User.ROLE_ADMIN)
def admin_room_type_edit_view(request, pk):
    """تعديل نوع غرفة (FR-15)"""
    rt = get_object_or_404(RoomType, pk=pk)
    form = RoomTypeForm(request.POST or None, request.FILES or None, instance=rt)
    if request.method == 'POST' and form.is_valid():
        rt = form.save()
        if form.cleaned_data.get('cover_image'):
            rt.images.update(is_cover=False)
            RoomTypeImage.objects.create(
                room_type=rt,
                image=form.cleaned_data['cover_image'],
                is_cover=True,
                alt_text=rt.name,
            )
        messages.success(request, f'Room type "{rt.name}" updated.')
        return redirect('admin_room_types')
    return render(request, 'rooms/admin_room_type_form.html', {'form': form, 'page_title': f'Edit {rt.name}', 'room_type': rt})


@role_required(User.ROLE_ADMIN)
def admin_room_type_toggle_view(request, pk):
    """تعطيل أو تفعيل نوع الغرفة بدل الحذف الفعلي لو عليه حجوزات (FR-18, BR-13, TC-17)"""
    if request.method == 'POST':
        rt = get_object_or_404(RoomType, pk=pk)
        action = request.POST.get('action', 'toggle')
        if action == 'delete':
            # لو في أي حجوزات مرتبطة بغرف من النوع ده نرفض الحذف ونقترح التعطيل
            has_reservations = rt.rooms.filter(reservations__isnull=False).exists()
            if has_reservations:
                rt.is_active = False
                rt.save(update_fields=['is_active'])
                messages.warning(request, f'"{rt.name}" has reservation history and cannot be deleted; it has been deactivated instead.')
                return redirect('admin_room_types')
        rt.is_active = not rt.is_active
        rt.save(update_fields=['is_active'])
        state = 'activated' if rt.is_active else 'deactivated'
        messages.info(request, f'Room type "{rt.name}" {state}.')
    return redirect('admin_room_types')


@role_required(User.ROLE_ADMIN)
def admin_rooms_view(request):
    """إدارة الغرف الفعلية وحالتها (FR-16, FR-17)"""
    rooms = Room.objects.select_related('room_type').order_by('room_number')
    return render(request, 'rooms/admin_rooms.html', {'rooms': rooms})


@role_required(User.ROLE_ADMIN)
def admin_room_create_view(request):
    """إضافة غرفة جديدة (FR-16)"""
    form = RoomForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        room = form.save()
        messages.success(request, f'Room {room.room_number} created.')
        return redirect('admin_rooms')
    return render(request, 'rooms/admin_room_form.html', {'form': form, 'page_title': 'Add Room'})


@role_required(User.ROLE_ADMIN)
def admin_room_edit_view(request, pk):
    """تعديل بيانات وحالة غرفة (FR-16, FR-17)"""
    room = get_object_or_404(Room, pk=pk)
    form = RoomForm(request.POST or None, instance=room)
    if request.method == 'POST' and form.is_valid():
        # منع وضع الغرفة تحت الصيانة لو فيها نزيل حالياً (SRS 9.5)
        if form.cleaned_data['status'] == Room.STATUS_MAINTENANCE and room.reservations.filter(status='checked_in').exists():
            messages.error(request, f'Room {room.room_number} currently has a checked-in guest and cannot be set to maintenance.')
        else:
            form.save()
            messages.success(request, f'Room {room.room_number} updated.')
            return redirect('admin_rooms')
    return render(request, 'rooms/admin_room_form.html', {'form': form, 'page_title': f'Edit Room {room.room_number}', 'room': room})


@role_required(User.ROLE_ADMIN)
def admin_room_toggle_view(request, pk):
    """تعطيل أو تفعيل غرفة بدل الحذف الفعلي (FR-18, BR-13)"""
    if request.method == 'POST':
        room = get_object_or_404(Room, pk=pk)
        room.is_active = not room.is_active
        room.save(update_fields=['is_active'])
        messages.info(request, f'Room {room.room_number} {"activated" if room.is_active else "deactivated"}.')
    return redirect('admin_rooms')


@role_required(User.ROLE_ADMIN)
def admin_settings_view(request):
    """تعديل إعدادات الفندق: الضريبة، رسوم الخدمة، مواعيد الدخول والخروج، ونافذة الإلغاء (FR-58)"""
    initial = {
        'hotel_name': Setting.get_value('hotel_name', 'Aurelia Grand Hotel'),
        'hotel_address': Setting.get_value('hotel_address', '142 Corniche El Nil, Zamalek, Cairo, Egypt'),
        'hotel_phone': Setting.get_value('hotel_phone', '+20 2 2735 8800'),
        'hotel_email': Setting.get_value('hotel_email', 'concierge@aureliagrand.com'),
        'hotel_hours': Setting.get_value('hotel_hours', '24/7 Front Desk & Concierge'),
        'tax_percent': Setting.get_decimal('tax_percent', '14.00'),
        'service_percent': Setting.get_decimal('service_percent', '12.00'),
        'check_in_time': Setting.get_value('check_in_time', '14:00'),
        'check_out_time': Setting.get_value('check_out_time', '12:00'),
        'cancellation_hours': Setting.get_int('cancellation_hours', 24),
    }
    form = HotelSettingsForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        for key, val in form.cleaned_data.items():
            Setting.objects.update_or_create(
                setting_key=key,
                defaults={'setting_value': str(val), 'updated_by': request.user},
            )
        messages.success(request, 'Hotel settings saved successfully.')
        return redirect('admin_settings')
    return render(request, 'rooms/admin_settings.html', {'form': form})
