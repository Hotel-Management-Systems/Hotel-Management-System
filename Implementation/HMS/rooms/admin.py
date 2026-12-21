from django.contrib import admin
from .models import Amenity, RoomType, RoomTypeImage, Room, Setting

# تسجيل موديلات الغرف والإعدادات
admin.site.register(Amenity)
admin.site.register(RoomType)
admin.site.register(RoomTypeImage)
admin.site.register(Room)
admin.site.register(Setting)
