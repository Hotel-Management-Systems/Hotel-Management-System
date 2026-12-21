import random
from datetime import date, timedelta, datetime
from decimal import Decimal
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from accounts.models import User, Guest
from rooms.models import Amenity, RoomType, RoomTypeImage, Room, Setting
from reservations.models import Reservation
from billing.models import Service, Charge, Invoice, Payment


def _ensure_luxury_webp(path: Path, size: tuple, palette: tuple, title: str, subtitle: str):
    """بتنشئ صورة WebP محلية بجودة عالية وحجم خفيف لو مش موجودة (عشان NFR-6 ومنع الروابط الخارجية)"""
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = size
    c1, c2, accent = palette

    # رسم تدرج لوني فخم من الكحلي/الأسود للون الدافئ
    img = Image.new('RGB', (w, h), c1)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        ratio = y / max(h - 1, 1)
        r = int(c1[0] * (1 - ratio) + c2[0] * ratio)
        g = int(c1[1] * (1 - ratio) + c2[1] * ratio)
        b = int(c1[2] * (1 - ratio) + c2[2] * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # دوائر إضاءة ذهبية ناعمة في الخلفية
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.ellipse([int(w * 0.55), int(h * 0.08), int(w * 0.95), int(h * 0.72)], fill=(*accent, 38))
    odraw.ellipse([int(w * 0.05), int(h * 0.45), int(w * 0.45), int(h * 0.95)], fill=(*accent, 26))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(w // 35, 12)))
    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')

    draw = ImageDraw.Draw(img)
    # إطار معماري رفيع بلون ذهبي
    pad = max(w // 32, 16)
    draw.rectangle([pad, pad, w - pad, h - pad], outline=accent, width=2)
    draw.rectangle([pad + 8, pad + 8, w - pad - 8, h - pad - 8], outline=(*accent,), width=1)

    # كتابة اسم الغرفة أو القسم في المنتصف بشكل أنيق
    try:
        font_lg = ImageFont.truetype("arial.ttf", max(w // 22, 22))
        font_sm = ImageFont.truetype("arial.ttf", max(w // 42, 14))
    except Exception:
        font_lg = ImageFont.load_default()
        font_sm = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), title, font=font_lg)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((w - tw) // 2, (h - th) // 2 - 18), title, fill=(248, 245, 238), font=font_lg)

    bbox2 = draw.textbbox((0, 0), subtitle, font=font_sm)
    sw = bbox2[2] - bbox2[0]
    draw.text(((w - sw) // 2, (h - th) // 2 + th + 12), subtitle, fill=accent, font=font_sm)

    img.save(path, 'WEBP', quality=82, method=6)


class Command(BaseCommand):
    help = 'تجهيز البيانات الأساسية والتجريبية لنظام إدارة الفندق (HMS)'

    def handle(self, *args, **options):
        self.stdout.write('Generating local WebP luxury assets...')
        self._generate_all_images()

        with transaction.atomic():
            self._seed_settings()
            self._seed_users_and_guests()
            self._seed_amenities_and_rooms()
            self._seed_services()
            self._seed_reservations()

        self.stdout.write(self.style.SUCCESS('HMS seed_data completed successfully!'))

    def _generate_all_images(self):
        # توليد كل الصور المحلية بصيغة WebP جوه static/img/
        img_root = Path(settings.BASE_DIR) / 'static' / 'img'
        navy = ((12, 20, 38), (28, 42, 72), (212, 175, 55))
        charcoal = ((18, 22, 30), (48, 38, 28), (212, 175, 55))
        emerald = ((13, 30, 34), (24, 58, 56), (222, 184, 75))
        royal = ((22, 16, 38), (48, 32, 66), (218, 178, 62))

        for idx, (pal, title, sub) in enumerate([
            (navy, 'AURELIA GRAND HOTEL', 'Timeless Luxury on the Nile'),
            (charcoal, 'ROYAL NILE SUITES', 'Panoramic Views & Private Terraces'),
            (emerald, 'BESPOKE HOSPITALITY', '24/7 Concierge & Fine Dining'),
        ], start=1):
            _ensure_luxury_webp(img_root / 'hero' / f'hero-{idx}.webp', (1600, 900), pal, title, sub)

        room_specs = [
            ('single', navy, 'Deluxe Single Room', ['Bedroom View', 'Work Lounge', 'Marble Bath', 'Nile Balcony', 'Evening Glow', 'Details']),
            ('double', emerald, 'Executive Double Room', ['King Suite', 'Lounge Area', 'Rain Shower', 'City Terrace', 'Reading Corner', 'Amenities']),
            ('suite', royal, 'Royal Nile Suite', ['Master Bedroom', 'Private Salon', 'Panoramic Terrace', 'Spa Bathroom', 'Dining Nook', 'Royal Details']),
        ]
        for prefix, pal, rtitle, subs in room_specs:
            for i, sub in enumerate(subs, start=1):
                _ensure_luxury_webp(img_root / 'rooms' / f'{prefix}-{i}.webp', (1200, 800), pal, rtitle, sub)

        for fname, pal, title, sub in [
            ('spa.webp', royal, 'Aurelia Spa & Hammam', 'Rejuvenate Mind & Body'),
            ('dining.webp', charcoal, 'Le Nil Fine Dining', 'Michelin-Inspired Cuisine'),
            ('pool.webp', navy, 'Infinity Rooftop Pool', 'Heated Year-Round'),
            ('concierge.webp', emerald, 'Private Concierge', 'Tailored Cairo Experiences'),
        ]:
            _ensure_luxury_webp(img_root / 'facilities' / fname, (800, 600), pal, title, sub)

        _ensure_luxury_webp(img_root / 'about' / 'lobby.webp', (1200, 800), navy, 'GRAND ATRIUM LOBBY', 'Established 1998 • Zamalek, Cairo')

        for idx, (pal, initials) in enumerate([(navy, 'N.H'), (emerald, 'K.M'), (royal, 'S.A')], start=1):
            _ensure_luxury_webp(img_root / 'avatars' / f'guest-{idx}.webp', (240, 240), pal, initials, 'Verified Guest')

    def _seed_settings(self):
        # إعدادات الفندق الافتراضية (ضريبة 14% وخدمة 12% حسب المطلوب)
        defaults = {
            'hotel_name': 'Aurelia Grand Hotel',
            'hotel_address': '142 Corniche El Nil, Zamalek, Cairo, Egypt',
            'hotel_phone': '+20 2 2735 8800',
            'hotel_email': 'concierge@aureliagrand.com',
            'hotel_hours': '24/7 Front Desk & Concierge',
            'tax_percent': '14.00',
            'service_percent': '12.00',
            'check_in_time': '14:00',
            'check_out_time': '12:00',
            'cancellation_hours': '24',
        }
        for key, val in defaults.items():
            Setting.objects.get_or_create(setting_key=key, defaults={'setting_value': val})

    def _seed_users_and_guests(self):
        # إنشاء 4 مستخدمين أساسيين: أدمن، ريسبشن، و2 نزلاء
        users_spec = [
            ('admin@hms.com', 'Omar El-Masry', '01000000001', 'Admin1234', User.ROLE_ADMIN, True),
            ('reception@hms.com', 'Sara Mansour', '01000000002', 'Recep1234', User.ROLE_RECEPTIONIST, False),
            ('guest1@hms.com', 'Youssef Adel', '01000000003', 'Guest1234', User.ROLE_GUEST, False),
            ('guest2@hms.com', 'Nourhan Hamed', '01000000004', 'Guest1234', User.ROLE_GUEST, False),
        ]
        for email, name, phone, pwd, role, is_super in users_spec:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'full_name': name,
                    'phone': phone,
                    'role': role,
                    'status': User.STATUS_ACTIVE,
                    'is_staff': is_super,
                    'is_superuser': is_super,
                },
            )
            if created:
                user.set_password(pwd)
                user.save()
            if role == User.ROLE_GUEST:
                Guest.objects.get_or_create(
                    user=user,
                    defaults={
                        'full_name': name,
                        'phone': phone,
                        'email': email,
                        'id_number': f'EG-{random.randint(10000000, 99999999)}',
                    },
                )

        # استكمال 20 سجل نزيل (منهم 18 بدون حساب للـ Walk-in والبيانات التجريبية)
        sample_names = [
            'Karim Mostafa', 'Salma Tarek', 'Hossam Ibrahim', 'Mariam Fawzy',
            'Tamer Hassan', 'Dina Khaled', 'Sherif Nabil', 'Laila Mahmoud',
            'Amr Soliman', 'Heba Samir', 'Mostafa Gamal', 'Rana Essam',
            'Khaled Reda', 'Aya Walid', 'Bassem Fathy', 'Farah Ashraf',
            'Ziad Sherif', 'Nadine Lotfy',
        ]
        for idx, name in enumerate(sample_names, start=10):
            phone = f'01110000{idx:03d}'
            Guest.objects.get_or_create(
                phone=phone,
                defaults={
                    'full_name': name,
                    'email': f'guest{idx}@example.com',
                    'id_number': f'2950101{idx:07d}',
                },
            )

    def _seed_amenities_and_rooms(self):
        # المميزات
        amenities_data = [
            ('High-Speed Wi-Fi', 'fa-wifi'),
            ('Climate Control', 'fa-snowflake'),
            ('55" Smart TV', 'fa-tv'),
            ('Rain Shower', 'fa-shower'),
            ('Stocked Minibar', 'fa-wine-glass-alt'),
            ('Private Balcony', 'fa-sun'),
            ('Nile View', 'fa-water'),
            ('24/7 Room Service', 'fa-concierge-bell'),
            ('Espresso Machine', 'fa-coffee'),
            ('In-Room Safe', 'fa-shield-alt'),
        ]
        amenities = {}
        for name, icon in amenities_data:
            obj, _ = Amenity.objects.get_or_create(name=name, defaults={'icon_class': icon})
            amenities[name] = obj

        # 3 أنواع غرف (Single, Double, Suite) مع 6 صور لكل نوع
        types_spec = [
            (
                'Single',
                'single',
                'An intimate sanctuary tailored for solo travelers, featuring Egyptian cotton linens, a dedicated marble workspace, and serene views.',
                1,
                Decimal('1800.00'),
                ['High-Speed Wi-Fi', 'Climate Control', '55" Smart TV', 'Rain Shower', 'In-Room Safe'],
                'single',
            ),
            (
                'Double',
                'double',
                'Spacious elegance with a plush king bed, sunlit lounge seating, stocked minibar, and private balcony overlooking Cairo.',
                2,
                Decimal('2800.00'),
                ['High-Speed Wi-Fi', 'Climate Control', '55" Smart TV', 'Rain Shower', 'Stocked Minibar', 'Private Balcony', 'In-Room Safe'],
                'double',
            ),
            (
                'Suite',
                'suite',
                'Our signature Royal Nile Suite offers a separate parlor, panoramic Nile terrace, espresso bar, and priority 24/7 butler service.',
                4,
                Decimal('5200.00'),
                list(amenities.keys()),
                'suite',
            ),
        ]

        room_types = {}
        for name, slug, desc, cap, price, am_names, prefix in types_spec:
            rt, _ = RoomType.objects.get_or_create(
                name=name,
                defaults={
                    'slug': slug,
                    'description': desc,
                    'capacity': cap,
                    'base_price': price,
                    'is_active': True,
                },
            )
            rt.amenities.set([amenities[a] for a in am_names])
            room_types[name] = rt
            if rt.images.count() == 0:
                for i in range(1, 7):
                    RoomTypeImage.objects.create(
                        room_type=rt,
                        static_path=f'img/rooms/{prefix}-{i}.webp',
                        is_cover=(i == 1),
                        alt_text=f'{name} Room - Photo {i}',
                    )

        # 30 غرفة فعلية (10 Single، 12 Double، 8 Suite)
        for i in range(1, 11):
            Room.objects.get_or_create(
                room_number=f'1{i:02d}',
                defaults={'room_type': room_types['Single'], 'floor': 1, 'status': Room.STATUS_AVAILABLE},
            )
        for i in range(1, 13):
            Room.objects.get_or_create(
                room_number=f'2{i:02d}',
                defaults={'room_type': room_types['Double'], 'floor': 2, 'status': Room.STATUS_AVAILABLE},
            )
        for i in range(1, 9):
            status = Room.STATUS_MAINTENANCE if i == 8 else Room.STATUS_AVAILABLE
            Room.objects.get_or_create(
                room_number=f'3{i:02d}',
                defaults={'room_type': room_types['Suite'], 'floor': 3, 'status': status},
            )

    def _seed_services(self):
        services = [
            ('Laundry & Dry Cleaning', Decimal('150.00')),
            ('Minibar Refreshment', Decimal('250.00')),
            ('Late Checkout (until 4:00 PM)', Decimal('600.00')),
            ('Airport Limousine Transfer', Decimal('450.00')),
            ('Spa & Hammam Access', Decimal('500.00')),
        ]
        for name, price in services:
            Service.objects.get_or_create(name=name, defaults={'default_price': price, 'is_active': True})

    def _seed_reservations(self):
        # لو في حجوزات بالفعل مش بنكرر الـ 200 حجز
        if Reservation.objects.count() >= 150:
            return

        rng = random.Random(42)
        today = timezone.localdate()
        guests = list(Guest.objects.all())
        rooms = list(Room.objects.exclude(status=Room.STATUS_MAINTENANCE).select_related('room_type'))
        services = list(Service.objects.all())
        staff = User.objects.filter(role__in=[User.ROLE_ADMIN, User.ROLE_RECEPTIONIST]).first()

        tax_pct = Setting.get_decimal('tax_percent', '14.00')
        service_pct = Setting.get_decimal('service_percent', '12.00')

        # تتبع الفترات المحجوزة لكل غرفة عشان مفيش تعارض
        room_schedule = {r.id: [] for r in rooms}
        created = 0
        attempts = 0
        seq = 1

        while created < 200 and attempts < 2500:
            attempts += 1
            room = rng.choice(rooms)
            guest = rng.choice(guests)
            offset = rng.randint(-55, 25)
            nights = rng.randint(1, 5)
            ci = today + timedelta(days=offset)
            co = ci + timedelta(days=nights)

            # التأكد من عدم وجود تداخل مع حجوزات الغرفة
            if any(ci < ex_co and co > ex_ci for ex_ci, ex_co in room_schedule[room.id]):
                continue

            # تحديد الحالة المناسبة للتاريخ
            if co <= today:
                res_status = Reservation.STATUS_CANCELLED if rng.random() < 0.12 else Reservation.STATUS_CHECKED_OUT
            elif ci <= today < co:
                res_status = Reservation.STATUS_CHECKED_IN
            else:
                res_status = Reservation.STATUS_CANCELLED if rng.random() < 0.08 else Reservation.STATUS_CONFIRMED

            if res_status != Reservation.STATUS_CANCELLED:
                room_schedule[room.id].append((ci, co))
                if res_status == Reservation.STATUS_CHECKED_IN:
                    room.status = Room.STATUS_OCCUPIED
                    room.save(update_fields=['status'])

            price = room.room_type.base_price
            res_no = f"RES-{today.strftime('%Y%m')}-{seq:04d}"
            seq += 1

            res = Reservation.objects.create(
                reservation_no=res_no,
                guest=guest,
                room=room,
                check_in=ci,
                check_out=co,
                num_guests=rng.randint(1, room.room_type.capacity),
                price_per_night=price,
                status=res_status,
                source=rng.choice([Reservation.SOURCE_ONLINE, Reservation.SOURCE_WALK_IN]),
                actual_check_in=timezone.now() - timedelta(days=max(0, (today - ci).days)) if res_status in (Reservation.STATUS_CHECKED_IN, Reservation.STATUS_CHECKED_OUT) else None,
                actual_check_out=timezone.now() - timedelta(days=max(0, (today - co).days)) if res_status == Reservation.STATUS_CHECKED_OUT else None,
                cancel_fee=price if res_status == Reservation.STATUS_CANCELLED and rng.random() < 0.3 else Decimal('0.00'),
                created_by=staff,
            )

            # إنشاء فاتورة ومدفوعات للحجوزات المكتملة والحالية عشان التقارير تشتغل
            if res_status in (Reservation.STATUS_CHECKED_OUT, Reservation.STATUS_CHECKED_IN):
                extra_total = Decimal('0.00')
                if rng.random() < 0.45 and services:
                    srv = rng.choice(services)
                    qty = rng.randint(1, 2)
                    Charge.objects.create(
                        reservation=res,
                        service=srv,
                        description=srv.name,
                        quantity=qty,
                        unit_price=srv.default_price,
                        added_by=staff,
                    )
                    extra_total = (srv.default_price * qty).quantize(Decimal('0.01'))

                room_total = (price * nights).quantize(Decimal('0.01'))
                subtotal = room_total + extra_total
                srv_charge = (subtotal * service_pct / Decimal('100')).quantize(Decimal('0.01'))
                tax_amt = ((subtotal + srv_charge) * tax_pct / Decimal('100')).quantize(Decimal('0.01'))
                total = (subtotal + srv_charge + tax_amt).quantize(Decimal('0.01'))

                inv = Invoice.objects.create(
                    invoice_no=f"INV-{today.strftime('%Y%m')}-{seq:04d}",
                    reservation=res,
                    room_total=room_total,
                    extra_total=extra_total,
                    service_charge=srv_charge,
                    tax=tax_amt,
                    total=total,
                    status=Invoice.STATUS_PAID if res_status == Reservation.STATUS_CHECKED_OUT else Invoice.STATUS_OPEN,
                )
                if res_status == Reservation.STATUS_CHECKED_OUT:
                    Payment.objects.create(
                        invoice=inv,
                        amount=total,
                        method=rng.choice([Payment.METHOD_CASH, Payment.METHOD_CARD]),
                        reference=f'SEED-{seq:04d}',
                        received_by=staff,
                    )
            created += 1
