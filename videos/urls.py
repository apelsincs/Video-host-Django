from django.urls import path
from . import views

app_name = 'videos'

urlpatterns = [
    # Главная страница
    path('', views.HomeView.as_view(), name='home'),
    
    # Детальная страница видео
    path('video/<slug:slug>/', views.VideoDetailView.as_view(), name='video_detail'),
    
    # Загрузка и редактирование видео
    path('upload/', views.VideoUploadView.as_view(), name='video_upload'),
    path('video/<slug:slug>/edit/', views.VideoUpdateView.as_view(), name='video_update'),
    path('video/<slug:slug>/delete/', views.VideoDeleteView.as_view(), name='video_delete'),
    
    # Категории
    path('category/<slug:slug>/', views.CategoryView.as_view(), name='category'),
    
    # Поиск
    path('search/', views.SearchView.as_view(), name='search'),
    
    # Лайки и комментарии
    path('video/<int:video_id>/like/', views.like_video, name='like_video'),
    path('video/<int:video_id>/comment/', views.add_comment, name='add_comment'),
    path('comment/<int:comment_id>/like/', views.like_comment, name='like_comment'),
    
    # Пользовательские страницы
    path('user/<str:username>/', views.user_videos, name='user_videos'),
    path('my-videos/', views.my_videos, name='my_videos'),
    
    # Тренды
    path('trending/', views.trending_videos, name='trending'),
    
    # Отслеживание просмотра
    path('video/<int:video_id>/track/', views.track_watch_progress, name='track_watch_progress'),
    
    # Встраивание видео
    path('video/<int:video_id>/embed/', views.video_embed, name='video_embed'),
]
