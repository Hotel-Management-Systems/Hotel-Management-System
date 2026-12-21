from django import forms


class WalkInGuestForm(forms.Form):
    """فورم بيانات نزيل الـ Walk-in في الاستقبال (BR-14)"""

    full_name = forms.CharField(max_length=150, label='Guest Full Name')
    phone = forms.CharField(max_length=30, label='Phone Number')
    id_number = forms.CharField(max_length=50, label='National ID / Passport Number')
    email = forms.EmailField(required=False, label='Email (Optional)')


class CheckInForm(forms.Form):
    """فورم تأكيد الهوية عند التشيك إن (FR-35)"""

    id_number = forms.CharField(max_length=50, label='National ID / Passport Number')
