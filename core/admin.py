from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as AdminUser
from .models import User, UserPreference

class UserPreferenceInline(admin.StackedInline):
    model = UserPreference
    can_delete = True
    # extra = 0

    def has_change_permission(self, request, obj = ...):
        return super().has_change_permission(request, obj)

@admin.register(User)
class UserAdmin(AdminUser):
    date_hierarchy = 'date_joined'
    ordering = ['-date_joined', ]
    list_display = ('phone', 'personal_id', 'name', 'name_en', 'staff_status', 'is_otp_verified', 'is_mail_verified', 'date_joined', 'last_login', )
    list_filter = ('groups', 'is_staff', 'is_mail_verified', 'is_otp_verified', )
    search_fields = ('name', 'name_en', 'phone', 'personal_id', )
    readonly_fields = ('id', 'date_joined', 'last_login', )
    fieldsets = AdminUser.fieldsets + (
      ('Other info', {
          'fields': ('name', 'name_en', 'user_type',  'phone', 'is_otp_verified', 'is_mail_verified', 'is_phone_verified', 'personal_id', 'date_of_birth', 'checked_consent', )
      }),
    )
    
    inlines = [
        UserPreferenceInline,
    ]

    def staff_status(self, obj):
        return obj.is_staff
    staff_status.boolean = True
    
