from decimal import Decimal
from django import forms
from .models import RoomType, Room, Amenity


class RoomTypeForm(forms.ModelForm):
    """فورم إضافة وتعديل نوع الغرفة من لوحة الأدمن (FR-15)"""

    cover_image = forms.ImageField(required=False, label='Upload New Cover Image (Optional)')

    class Meta:
        model = RoomType
        fields = ['name', 'description', 'capacity', 'base_price', 'amenities', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'amenities': forms.CheckboxSelectMultiple(),
        }

    def clean_capacity(self):
        cap = self.cleaned_data['capacity']
        if cap < 1 or cap > 10:
            raise forms.ValidationError('Capacity must be between 1 and 10 guests.')
        return cap

    def clean_base_price(self):
        price = self.cleaned_data['base_price']
        if price <= Decimal('0.00'):
            raise forms.ValidationError('Base price must be greater than 0 EGP.')
        return price


class RoomForm(forms.ModelForm):
    """فورم إضافة وتعديل الغرفة الفعلية (FR-16)"""

    class Meta:
        model = Room
        fields = ['room_number', 'room_type', 'floor', 'status', 'is_active']

    def clean_floor(self):
        floor = self.cleaned_data['floor']
        if floor < 1:
            raise forms.ValidationError('Floor must be 1 or higher.')
        return floor


class HotelSettingsForm(forms.Form):
    """فورم تعديل إعدادات الفندق العامة والضريبة والخدمة (FR-58)"""

    hotel_name = forms.CharField(max_length=120, label='Hotel Name')
    hotel_address = forms.CharField(max_length=255, label='Address')
    hotel_phone = forms.CharField(max_length=50, label='Phone')
    hotel_email = forms.EmailField(label='Email')
    hotel_hours = forms.CharField(max_length=120, label='Working Hours')
    tax_percent = forms.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=50, label='Tax (%)')
    service_percent = forms.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=50, label='Service Charge (%)')
    check_in_time = forms.CharField(max_length=20, label='Check-in Time (HH:MM)')
    check_out_time = forms.CharField(max_length=20, label='Check-out Time (HH:MM)')
    cancellation_hours = forms.IntegerField(min_value=0, max_value=168, label='Free Cancellation Window (Hours before 2:00 PM)')
