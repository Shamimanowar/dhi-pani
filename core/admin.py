from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as AdminUser
from .models import ApplicationToken, User, UserPreference, OTPRecord, Factory, SensorData, SensorDataRange
from django.utils.translation import ngettext
from django.contrib import admin, messages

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
          'fields': ('name', 'name_en', 'user_type',  'phone', 'gender', 'profession', 'is_otp_verified', 'is_mail_verified', 'is_phone_verified', 'personal_id', 'date_of_birth', )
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
    

@admin.register(SensorData)
class SensorDataAdmin(admin.ModelAdmin):
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    list_display = ("id", "topic_id", "ph", "do", "tds", "tss", "bod", "cod", "color", "temperature", "timestamp")
    search_fields = ("topic_id", "timestamp", "factory__factory_name", "factory__factory_id", "factory__city")
    list_filter = ("timestamp", 'factory__factory_name', 'factory__factory_id', 'factory__city', 'factory__managed_by__name')


@admin.register(SensorDataRange)
class SensorDataRangeAdmin(admin.ModelAdmin):
    date_hierarchy = 'updated_at'
    ordering = ['-updated_at']
    list_display = ("ph_min", "ph_max", "do_min", "do_max", "tds_min", "tds_max", "tss_min", "tss_max", "bod_min", "bod_max", "cod_min", "cod_max", "color_min", "color_max", "temperature_min", "temperature_max")
    list_filter = ("updated_at", )

@admin.register(Factory)
class FactoryAdmin(admin.ModelAdmin):
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    list_display = ("factory_id", "factory_name", "city", "zip_code", "managed_by", "timestamp")
    search_fields = ("factory_name", "city", "zip_code")
    list_filter = ("city",)
    
@admin.register(ApplicationToken)
class ApplicationTokenAdmin(admin.ModelAdmin):
    date_hierarchy = 'created_at'
    ordering = ['created_at', ]
    list_display = ('app_name', 'token', 'activated', 'valid', 'created_at', 'updated_at', )
    search_fields = ('app_name', )
    readonly_fields = ('token', 'id', )
    list_filter = ('activated', )
    actions = [
        'regenerate_token',
    ]

    def has_delete_permission(self, request, obj=None):
        return request.user and request.user.is_superuser

    # def has_change_permission(self, request, obj=None):
    #     return request.user and request.user.is_superuser

    def valid(self, obj):
        return obj.is_valid()

    valid.boolean = True

    @admin.action(description='Regenerate Token')
    def regenerate_token(self, request, queryset):
        for entry in queryset:
            entry.regenerate_token()

        self.message_user(request, ngettext(
            '%d application token was regenerated',
            '%d application tokens were regenerated',
            queryset.count(),
        ) % queryset.count(), messages.SUCCESS)