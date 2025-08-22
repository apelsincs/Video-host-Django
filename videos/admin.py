from django.contrib import admin
from .models import Category, Video, Comment, VideoView, UserProfile


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'category', 'views', 'is_public', 'created_at']
    list_filter = ['category', 'is_public', 'is_featured', 'created_at']
    search_fields = ['title', 'description', 'author__username']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['views', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'slug', 'description', 'category', 'author')
        }),
        ('Файлы', {
            'fields': ('video_file', 'thumbnail', 'duration')
        }),
        ('Настройки', {
            'fields': ('is_public', 'is_featured')
        }),
        ('Статистика', {
            'fields': ('views', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['video', 'author', 'content_preview', 'created_at']
    list_filter = ['created_at', 'video__category']
    search_fields = ['content', 'author__username', 'video__title']
    readonly_fields = ['created_at', 'updated_at']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Содержание'


@admin.register(VideoView)
class VideoViewAdmin(admin.ModelAdmin):
    list_display = ['video', 'user', 'ip_address', 'viewed_at']
    list_filter = ['viewed_at', 'video__category']
    search_fields = ['video__title', 'user__username', 'ip_address']
    readonly_fields = ['viewed_at']


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'channel_name', 'total_views', 'total_likes', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'channel_name', 'bio']
    readonly_fields = ['total_views', 'total_likes', 'created_at', 'updated_at']