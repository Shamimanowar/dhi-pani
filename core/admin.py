from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as AdminUser
from .models import User, UserPreference, OTPRecord, Profession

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
          'fields': ('name', 'name_en', 'user_type',  'phone', 'gender', 'profession', 'is_otp_verified', 'is_mail_verified', 'is_phone_verified', 'personal_id', 'date_of_birth', 'checked_consent', )
      }),
    )
    
    inlines = [
        UserPreferenceInline,
    ]

    def staff_status(self, obj):
        return obj.is_staff
    staff_status.boolean = True
    
@admin.register(OTPRecord)
class OTPRecordAdmin(admin.ModelAdmin):
    date_hierarchy = 'created_at'
    ordering = ['-created_at', ]
    list_display = ('otp_id', 'token', 'number', 'message_id', 'valid', 'used', 'created_at', 'updated_at', )
    list_filter = ('used', )
    search_fields = ('token', 'number', )

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user and request.user.is_superuser

    def otp_id(self, obj):
        return obj.__str__()

    def valid(self, obj):
        return obj.validate_timeout()

    valid.boolean = True
    

@admin.register(Profession)
class ProfessionAdmin(admin.ModelAdmin):
    date_hierarchy = 'created_at'
    ordering = ['-created_at', ]
    list_display = ('name', 'description', 'created_at', )
    search_fields = ('name', 'description', )
    list_filter = ('created_at', )

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user and request.user.is_superuser