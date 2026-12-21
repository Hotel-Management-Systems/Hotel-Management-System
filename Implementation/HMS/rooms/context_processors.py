from rooms.models import Setting


def hotel_settings(request):
    """بيبعت إعدادات الفندق العامة لكل القوالب أوتوماتيك"""
    return {
        'hotel_name': Setting.get_value('hotel_name', 'Aurelia Grand Hotel'),
        'hotel_address': Setting.get_value('hotel_address', '142 Corniche El Nil, Zamalek, Cairo, Egypt'),
        'hotel_phone': Setting.get_value('hotel_phone', '+20 2 2735 8800'),
        'hotel_email': Setting.get_value('hotel_email', 'concierge@aureliagrand.com'),
        'hotel_hours': Setting.get_value('hotel_hours', '24/7 Front Desk & Concierge'),
        'check_in_time_display': Setting.get_value('check_in_time', '2:00 PM'),
        'check_out_time_display': Setting.get_value('check_out_time', '12:00 PM'),
    }
