from django.contrib import admin
from .models import UserPreference, WatchHistory, VideoRecommendation, CategoryPreference, CollaborativeFiltering


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Пользователь', {
            'fields': ('user',)
        }),
        ('Предпочтения по категориям', {
            'fields': ('entertainment_weight', 'education_weight', 'music_weight', 'gaming_weight', 'news_weight', 'sports_weight')
        }),
        ('Предпочтения по длительности', {
            'fields': ('short_video_preference', 'medium_video_preference', 'long_video_preference')
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(WatchHistory)
class WatchHistoryAdmin(admin.ModelAdmin):
    list_display = ['user', 'video', 'completion_rate', 'liked', 'started_at']
    list_filter = ['liked', 'shared', 'commented', 'started_at']
    search_fields = ['user__username', 'video__title']
    readonly_fields = ['started_at', 'finished_at']


@admin.register(VideoRecommendation)
class VideoRecommendationAdmin(admin.ModelAdmin):
    list_display = ['user', 'video', 'score', 'reason', 'is_shown', 'is_clicked', 'created_at']
    list_filter = ['is_shown', 'is_clicked', 'created_at']
    search_fields = ['user__username', 'video__title', 'reason']
    readonly_fields = ['created_at', 'shown_at', 'clicked_at']


@admin.register(CategoryPreference)
class CategoryPreferenceAdmin(admin.ModelAdmin):
    list_display = ['user', 'category', 'preference_score', 'total_views', 'total_likes', 'updated_at']
    list_filter = ['category', 'updated_at']
    search_fields = ['user__username', 'category__name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CollaborativeFiltering)
class CollaborativeFilteringAdmin(admin.ModelAdmin):
    list_display = ['user', 'similar_user', 'similarity_score', 'updated_at']
    list_filter = ['updated_at']
    search_fields = ['user__username', 'similar_user__username']
    readonly_fields = ['created_at', 'updated_at']