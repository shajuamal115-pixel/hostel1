from django.contrib import admin

from .models import Allocation, Complaint, Hostel, Room

admin.site.register(Hostel)
admin.site.register(Room)
admin.site.register(Allocation)
admin.site.register(Complaint)

# Register your models here.
