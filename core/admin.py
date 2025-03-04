from django.contrib import admin
from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    date_hierarchy = 'date_joined'
    ordering = ['-date_joined', ]
    list_display = ('phone', 'personal_id', 'name', 'name_en', 'staff_status', 'is_active', 'is_otp_verified', 'is_mail_verified', 'date_joined', 'last_login', )
    list_filter = ('groups', 'is_staff', 'is_mail_verified', 'is_otp_verified', )
    search_fields = ('name', 'name_en', 'phone', 'personal_id', )
    readonly_fields = ('id', 'date_joined', 'last_login', )


    def staff_status(self, obj):
        return obj.is_staff
    staff_status.boolean = True
    
