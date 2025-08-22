from django.contrib import admin
from .models import UserProfile, Subscription, Playlist, PlaylistVideo, UserActivity, Notification


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'channel_name', 'total_subscribers', 'is_public', 'created_at']
    list_filter = ['is_public', 'show_subscribers', 'allow_comments', 'created_at']
    search_fields = ['user__username', 'channel_name', 'bio']
    readonly_fields = ['total_views', 'total_likes', 'total_subscribers', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('user', 'avatar', 'channel_name', 'bio', 'channel_description')
        }),
        ('Социальные сети', {
            'fields': ('website', 'twitter', 'instagram', 'facebook'),
            'classes': ('collapse',)
        }),
        ('Настройки приватности', {
            'fields': ('is_public', 'show_subscribers', 'allow_comments')
        }),
        ('Статистика', {
            'fields': ('total_views', 'total_likes', 'total_subscribers', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['subscriber', 'channel', 'notifications_enabled', 'subscribed_at']
    list_filter = ['notifications_enabled', 'email_notifications', 'subscribed_at']
    search_fields = ['subscriber__username', 'channel__username']
    readonly_fields = ['subscribed_at']


@admin.register(Playlist)
class PlaylistAdmin(admin.ModelAdmin):
    list_display = ['name', 'creator', 'is_public', 'is_featured', 'views', 'created_at']
    list_filter = ['is_public', 'is_featured', 'created_at']
    search_fields = ['name', 'description', 'creator__username']
    readonly_fields = ['views', 'created_at', 'updated_at']


class PlaylistVideoInline(admin.TabularInline):
    model = PlaylistVideo
    extra = 0
    readonly_fields = ['added_at']


@admin.register(PlaylistVideo)
class PlaylistVideoAdmin(admin.ModelAdmin):
    list_display = ['playlist', 'video', 'position', 'added_at']
    list_filter = ['added_at', 'playlist__creator']
    search_fields = ['playlist__name', 'video__title']
    readonly_fields = ['added_at']


@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    list_display = ['user', 'activity_type', 'description', 'created_at']
    list_filter = ['activity_type', 'created_at']
    search_fields = ['user__username', 'description']
    readonly_fields = ['created_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'notification_type', 'title', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'is_email_sent', 'created_at']
    search_fields = ['recipient__username', 'sender__username', 'title', 'message']
    readonly_fields = ['created_at', 'read_at']
    
    actions = ['mark_as_read', 'mark_as_unread']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = 'Отметить как прочитанные'
    
    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
    mark_as_unread.short_description = 'Отметить как непрочитанные'