from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # Профили пользователей
    path('profile/edit/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('profile/<str:username>/', views.ProfileView.as_view(), name='profile'),
    
    # Личный кабинет
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Подписки
    path('subscribe/<str:username>/', views.subscribe, name='subscribe'),
    path('subscriptions/', views.subscriptions, name='subscriptions'),
    path('subscribers/', views.subscribers, name='subscribers'),
    
    # Плейлисты
    path('playlists/', views.PlaylistListView.as_view(), name='playlists'),
    path('playlist/<int:pk>/', views.PlaylistDetailView.as_view(), name='playlist_detail'),
    path('playlist/create/', views.PlaylistCreateView.as_view(), name='playlist_create'),
    path('playlist/<int:pk>/edit/', views.PlaylistUpdateView.as_view(), name='playlist_edit'),
    path('video/<int:video_id>/add-to-playlist/<int:playlist_id>/', views.add_to_playlist, name='add_to_playlist'),
    
    # Уведомления
    path('notifications/', views.notifications, name='notifications'),
    path('notification/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    
    # История и любимые
    path('watch-history/', views.watch_history, name='watch_history'),
    path('liked-videos/', views.liked_videos, name='liked_videos'),
    
    # Аналитика
    path('analytics/', views.channel_analytics, name='channel_analytics'),
]
