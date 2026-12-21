import threading
from datetime import timedelta, datetime, time
from decimal import Decimal
from django.test import TestCase, TransactionTestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.db import connections

from accounts.models import User, Guest
from rooms.models import RoomType, Room, Setting
from reservations.models import Reservation
from reservations.services import (
    RoomUnavailableError,
    validate_stay_dates,
    get_available_rooms_for_dates,
    calculate_price_breakdown,
    calculate_cancellation_fee,
    create_reservation_atomic,
)
from billing.models import Invoice
from billing.services import PaymentError, sync_invoice_for_reservation, record_payment_atomic


class HMSCoreTests(TestCase):
    """اختبارات شاملة لقواعد العمل والأمان في نظام إدارة الفندق (HMS)"""

    def setUp(self):
        # تجهيز الإعدادات الأساسية: خدمة 12% وضريبة 14%
        Setting.objects.create(setting_key='service_percent', setting_value='12.00')
        Setting.objects.create(setting_key='tax_percent', setting_value='14.00')
        Setting.objects.create(setting_key='check_in_time', setting_value='14:00')
        Setting.objects.create(setting_key='cancellation_hours', setting_value='24')

        self.guest_user = User.objects.create_user(
            email='guest@test.com', full_name='Test Guest', phone='01011111111', password='Password1', role=User.ROLE_GUEST
        )
        self.guest_profile = Guest.objects.create(
            user=self.guest_user, full_name='Test Guest', phone='01011111111', email='guest@test.com'
        )
        self.recep_user = User.objects.create_user(
            email='recep@test.com', full_name='Test Recep', phone='01022222222', password='Password1', role=User.ROLE_RECEPTIONIST
        )
        self.admin_user = User.objects.create_user(
            email='admin@test.com', full_name='Test Admin', phone='01033333333', password='Password1', role=User.ROLE_ADMIN, is_staff=True
        )

        self.rt_double = RoomType.objects.create(
            name='Double', slug='double', description='Double room', capacity=2, base_price=Decimal('1000.00'), is_active=True
        )
        self.room_201 = Room.objects.create(room_number='201', room_type=self.rt_double, floor=2, status=Room.STATUS_AVAILABLE)
        self.room_202 = Room.objects.create(room_number='202', room_type=self.rt_double, floor=2, status=Room.STATUS_MAINTENANCE)

    def test_password_rules_7_vs_8_chars(self):
        """TC-03: رفض الباسورد من 7 حروف وقبول 8 حروف بحرف ورقم"""
        c = Client()
        resp7 = c.post(reverse('register'), {
            'full_name': 'User Seven', 'email': 'u7@test.com', 'phone': '01099999991',
            'password': 'Abc1234', 'confirm_password': 'Abc1234',
        })
        self.assertEqual(resp7.status_code, 200)
        self.assertFalse(User.objects.filter(email='u7@test.com').exists())

        resp8 = c.post(reverse('register'), {
            'full_name': 'User Eight', 'email': 'u8@test.com', 'phone': '01099999992',
            'password': 'Abc12345', 'confirm_password': 'Abc12345',
        })
        self.assertEqual(resp8.status_code, 302)
        self.assertTrue(User.objects.filter(email='u8@test.com').exists())

    def test_duplicate_email_rejected(self):
        """TC-02: رفض التسجيل بإيميل مسجل مسبقاً"""
        c = Client()
        resp = c.post(reverse('register'), {
            'full_name': 'Dup User', 'email': 'guest@test.com', 'phone': '01099999993',
            'password': 'Abc12345', 'confirm_password': 'Abc12345',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.filter(email='guest@test.com').count(), 1)

    def test_role_access_guest_opening_admin_url_returns_403(self):
        """TC-05: النزيل لو فتح رابط الأدمن لازم يرجع 403"""
        c = Client()
        c.force_login(self.guest_user)
        resp = c.get(reverse('admin_rooms'))
        self.assertEqual(resp.status_code, 403)

    def test_overlap_boundaries_and_maintenance_exclusion(self):
        """TC-09 & TC-10: حجز 10-12 يسمح بالبحث 12-14 ويرفض 11-13، وغرفة الصيانة لا تظهر"""
        today = timezone.localdate()
        d10 = today + timedelta(days=10)
        d11 = today + timedelta(days=11)
        d12 = today + timedelta(days=12)
        d13 = today + timedelta(days=13)
        d14 = today + timedelta(days=14)

        Reservation.objects.create(
            reservation_no='RES-OV-1', guest=self.guest_profile, room=self.room_201,
            check_in=d10, check_out=d12, num_guests=2, price_per_night=Decimal('1000.00'),
            status=Reservation.STATUS_CONFIRMED,
        )

        # بحث 12-14 لازم يرجع غرفة 201 (نفس يوم الخروج متاح) ولا يرجع 202 (صيانة)
        free_12_14 = list(get_available_rooms_for_dates(d12, d14))
        self.assertIn(self.room_201, free_12_14)
        self.assertNotIn(self.room_202, free_12_14)

        # بحث 11-13 يتداخل مع 10-12 فلا يرجع 201
        free_11_13 = list(get_available_rooms_for_dates(d11, d13))
        self.assertNotIn(self.room_201, free_11_13)

    def test_30_vs_31_nights_and_guests_over_capacity(self):
        """TC-07 & TC-08: قبول 30 ليلة ورفض 31 ليلة، ورفض عدد نزلاء أكبر من السعة"""
        today = timezone.localdate()
        errs_30, n30 = validate_stay_dates(today, today + timedelta(days=30), 2, max_capacity=2)
        self.assertEqual(errs_30, {})
        self.assertEqual(n30, 30)

        errs_31, _ = validate_stay_dates(today, today + timedelta(days=31), 2, max_capacity=2)
        self.assertIn('check_out', errs_31)

        errs_cap, _ = validate_stay_dates(today, today + timedelta(days=2), 4, max_capacity=2)
        self.assertIn('guests', errs_cap)

    def test_price_calculation_breakdown(self):
        """TC-12: 3 ليالي × 1000 = 3000، خدمة 12% = 360، ضريبة 14% = 470.40، الإجمالي = 3830.40"""
        bd = calculate_price_breakdown(Decimal('1000.00'), 3)
        self.assertEqual(bd['room_total'], Decimal('3000.00'))
        self.assertEqual(bd['service_charge'], Decimal('360.00'))
        self.assertEqual(bd['tax'], Decimal('470.40'))
        self.assertEqual(bd['total'], Decimal('3830.40'))

    def test_cancellation_fee_30h_vs_10h(self):
        """TC-13: الإلغاء قبل 30 ساعة مجاني، وقبل 10 ساعات يخصم ليلة واحدة"""
        ci = timezone.localdate() + timedelta(days=5)
        res = Reservation(
            reservation_no='RES-CAN-1', guest=self.guest_profile, room=self.room_201,
            check_in=ci, check_out=ci + timedelta(days=2), num_guests=1,
            price_per_night=Decimal('1000.00'), status=Reservation.STATUS_CONFIRMED,
        )
        ci_2pm = timezone.make_aware(datetime.combine(ci, time(14, 0)))

        fee_30h = calculate_cancellation_fee(res, now=ci_2pm - timedelta(hours=30))
        self.assertEqual(fee_30h, Decimal('0.00'))

        fee_10h = calculate_cancellation_fee(res, now=ci_2pm - timedelta(hours=10))
        self.assertEqual(fee_10h, Decimal('1000.00'))

    def test_check_in_tomorrow_refused(self):
        """TC-14: رفض التشيك إن لحجز موعده غداً (BR-10)"""
        tomorrow = timezone.localdate() + timedelta(days=1)
        res = Reservation.objects.create(
            reservation_no='RES-EARLY-1', guest=self.guest_profile, room=self.room_201,
            check_in=tomorrow, check_out=tomorrow + timedelta(days=2), num_guests=1,
            price_per_night=Decimal('1000.00'), status=Reservation.STATUS_CONFIRMED,
        )
        c = Client()
        c.force_login(self.recep_user)
        c.post(reverse('check_in_reservation', args=[res.reservation_no]), {'id_number': '1234567890'})
        res.refresh_from_db()
        self.assertEqual(res.status, Reservation.STATUS_CONFIRMED)

    def test_checkout_with_balance_refused_and_overpayment_rejected(self):
        """TC-15 & TC-16: رفض التشيك أوت لو الرصيد > 0، ورفض دفع مبلغ أكبر من المتبقي"""
        today = timezone.localdate()
        res = Reservation.objects.create(
            reservation_no='RES-CO-1', guest=self.guest_profile, room=self.room_201,
            check_in=today - timedelta(days=1), check_out=today, num_guests=1,
            price_per_night=Decimal('1000.00'), status=Reservation.STATUS_CHECKED_IN,
        )
        self.room_201.status = Room.STATUS_OCCUPIED
        self.room_201.save()

        inv = sync_invoice_for_reservation(res)
        # الفاتورة لسه مفتوحة فالتشيك أوت يترفض
        c = Client()
        c.force_login(self.recep_user)
        c.post(reverse('check_out_reservation', args=[res.reservation_no]))
        res.refresh_from_db()
        self.assertEqual(res.status, Reservation.STATUS_CHECKED_IN)

        # دفع مبلغ أكبر من المتبقي يترفض
        with self.assertRaises(PaymentError):
            record_payment_atomic(inv, inv.total + Decimal('100.00'), 'cash', received_by=self.recep_user)

        # دفع المبلغ الكامل وبعدها التشيك أوت ينجح والغرفة ترجع Available
        record_payment_atomic(inv, inv.total, 'cash', received_by=self.recep_user)
        c.post(reverse('check_out_reservation', args=[res.reservation_no]))
        res.refresh_from_db()
        self.room_201.refresh_from_db()
        self.assertEqual(res.status, Reservation.STATUS_CHECKED_OUT)
        self.assertEqual(self.room_201.status, Room.STATUS_AVAILABLE)


class ConcurrentBookingTests(TransactionTestCase):
    """TC-11: اختبار الحجز المتزامن لآخر غرفة متاحة يضمن إنشاء حجز واحد فقط"""

    def test_concurrent_booking_last_room_creates_only_one(self):
        rt = RoomType.objects.create(
            name='Suite', slug='suite', description='Suite', capacity=2, base_price=Decimal('3000.00'), is_active=True
        )
        Room.objects.create(room_number='301', room_type=rt, floor=3, status=Room.STATUS_AVAILABLE)
        g1 = Guest.objects.create(full_name='G1', phone='01000000111')
        g2 = Guest.objects.create(full_name='G2', phone='01000000222')

        ci = timezone.localdate() + timedelta(days=3)
        co = ci + timedelta(days=2)

        results = {'ok': 0, 'fail': 0}
        lock = threading.Lock()
        barrier = threading.Barrier(2)

        def worker(guest):
            try:
                barrier.wait(timeout=5)
                create_reservation_atomic(guest, rt, ci, co, 2)
                with lock:
                    results['ok'] += 1
            except Exception:
                with lock:
                    results['fail'] += 1
            finally:
                connections.close_all()

        t1 = threading.Thread(target=worker, args=(g1,))
        t2 = threading.Thread(target=worker, args=(g2,))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        self.assertEqual(results['ok'], 1)
        self.assertEqual(results['fail'], 1)
        self.assertEqual(Reservation.objects.filter(room__room_type=rt).count(), 1)
