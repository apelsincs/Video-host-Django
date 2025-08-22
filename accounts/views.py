from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.http import JsonResponse
from django.views.generic import DetailView, UpdateView, ListView, CreateView
from django.urls import reverse_lazy
from django.db.models import Q, Count, Max
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

from .models import UserProfile, Subscription, Playlist, UserActivity, Notification, PlaylistVideo
from .forms import UserProfileForm, PlaylistForm
from videos.models import Video
from recommendations.services import AnalyticsService
from recommendations.models import WatchHistory


class ProfileView(DetailView):
    """Просмотр профиля пользователя"""
    model = User
    template_name = 'accounts/profile.html'
    context_object_name = 'profile_user'
    slug_field = 'username'
    slug_url_kwarg = 'username'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.object
        
        # Получаем видео пользователя
        videos = Video.objects.filter(author=user, is_public=True).order_by('-created_at')[:6]
        context['videos'] = videos
        context['total_videos'] = Video.objects.filter(author=user, is_public=True).count()
        
        # Статистика
        total_views = sum(video.views for video in videos)
        total_likes = sum(video.likes.count() for video in videos)
        context['total_views'] = total_views
        context['total_likes'] = total_likes
        
        # Проверяем подписку
        if self.request.user.is_authenticated and self.request.user != user:
            context['is_subscribed'] = Subscription.objects.filter(
                subscriber=self.request.user,
                channel=user
            ).exists()
        
        # Получаем подписчиков и подписки
        context['subscribers_count'] = Subscription.objects.filter(channel=user).count()
        context['subscriptions_count'] = Subscription.objects.filter(subscriber=user).count()
        
        # Получаем плейлисты
        context['playlists'] = Playlist.objects.filter(creator=user, is_public=True)[:3]
        
        return context


class ProfileEditView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование профиля"""
    model = UserProfile
    form_class = UserProfileForm
    template_name = 'accounts/profile_edit.html'
    def get_success_url(self):
        """Возвращает URL для перенаправления после успешного сохранения"""
        return reverse_lazy('accounts:profile', kwargs={'username': self.request.user.username})
    
    def test_func(self):
        """Проверяет, является ли пользователь владельцем профиля"""
        profile = self.get_object()
        return self.request.user == profile.user
    
    def get_object(self, queryset=None):
        """Получает профиль текущего пользователя"""
        try:
            return self.request.user.user_profile
        except UserProfile.DoesNotExist:
            # Создаем профиль, если его нет
            profile = UserProfile.objects.create(user=self.request.user)
            return profile
    
    def form_valid(self, form):
        """Сохраняет изменения"""
        response = super().form_valid(form)
        messages.success(self.request, 'Профиль успешно обновлен!')
        return response


@login_required
def dashboard(request):
    """Личный кабинет пользователя"""
    user = request.user
    
    # Получаем аналитику
    analytics = AnalyticsService.get_user_analytics(user)
    
    # Получаем последние видео
    recent_videos = Video.objects.filter(author=user).order_by('-created_at')[:5]
    
    # Получаем последние активности
    recent_activities = UserActivity.objects.filter(user=user).order_by('-created_at')[:10]
    
    # Получаем непрочитанные уведомления
    unread_notifications = Notification.objects.filter(
        recipient=user,
        is_read=False
    ).order_by('-created_at')[:5]
    
    # Статистика канала
    channel_stats = {
        'total_videos': Video.objects.filter(author=user).count(),
        'total_views': sum(video.views for video in Video.objects.filter(author=user)),
        'total_likes': sum(video.likes.count() for video in Video.objects.filter(author=user)),
        'subscribers': Subscription.objects.filter(channel=user).count(),
    }
    
    context = {
        'analytics': analytics,
        'recent_videos': recent_videos,
        'recent_activities': recent_activities,
        'unread_notifications': unread_notifications,
        'channel_stats': channel_stats,
    }
    
    return render(request, 'accounts/dashboard.html', context)


@login_required
@require_POST
def subscribe(request, username):
    """Подписка/отписка от канала"""
    channel = get_object_or_404(User, username=username)
    
    if request.user == channel:
        return JsonResponse({'error': 'Нельзя подписаться на свой канал'})
    
    subscription, created = Subscription.objects.get_or_create(
        subscriber=request.user,
        channel=channel
    )
    
    if created:
        # Создаем уведомление
        Notification.objects.create(
            recipient=channel,
            notification_type='new_subscriber',
            sender=request.user,
            title=f'Новый подписчик',
            message=f'{request.user.username} подписался на ваш канал'
        )
        
        # Создаем активность
        UserActivity.objects.create(
            user=request.user,
            activity_type='subscription',
            target_user=channel,
            description=f'Подписался на {channel.username}'
        )
        
        return JsonResponse({'status': 'subscribed'})
    else:
        subscription.delete()
        return JsonResponse({'status': 'unsubscribed'})


@login_required
def subscriptions(request):
    """Страница подписок пользователя"""
    subscriptions_list = Subscription.objects.filter(subscriber=request.user).select_related('channel')
    
    # Получаем видео от подписок
    subscribed_channels = [sub.channel for sub in subscriptions_list]
    videos = Video.objects.filter(
        author__in=subscribed_channels,
        is_public=True
    ).order_by('-created_at')
    
    # Пагинация
    paginator = Paginator(videos, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'subscriptions': subscriptions_list,
        'videos': page_obj,
    }
    
    return render(request, 'accounts/subscriptions.html', context)


@login_required
def subscribers(request):
    """Страница подписчиков"""
    subscribers_list = Subscription.objects.filter(channel=request.user).select_related('subscriber')
    
    # Пагинация
    paginator = Paginator(subscribers_list, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'subscribers': page_obj,
    }
    
    return render(request, 'accounts/subscribers.html', context)


class PlaylistListView(LoginRequiredMixin, ListView):
    """Список плейлистов пользователя"""
    model = Playlist
    template_name = 'accounts/playlists.html'
    context_object_name = 'playlists'
    
    def get_queryset(self):
        return Playlist.objects.filter(creator=self.request.user).order_by('-created_at')


class PlaylistDetailView(DetailView):
    """Детальная страница плейлиста"""
    model = Playlist
    template_name = 'accounts/playlist_detail.html'
    context_object_name = 'playlist'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        playlist = self.object
        
        # Получаем видео в плейлисте
        videos = Video.objects.filter(playlists__playlist=playlist).order_by('playlists__position')
        context['videos'] = videos
        
        return context


class PlaylistCreateView(LoginRequiredMixin, CreateView):
    """Создание плейлиста"""
    model = Playlist
    form_class = PlaylistForm
    template_name = 'accounts/playlist_form.html'
    success_url = reverse_lazy('playlists')
    
    def form_valid(self, form):
        form.instance.creator = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, 'Плейлист создан!')
        return response


class PlaylistUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование плейлиста"""
    model = Playlist
    form_class = PlaylistForm
    template_name = 'accounts/playlist_form.html'
    
    def test_func(self):
        playlist = self.get_object()
        return self.request.user == playlist.creator
    
    def get_success_url(self):
        return reverse_lazy('playlist_detail', kwargs={'pk': self.object.pk})


@login_required
@require_POST
def add_to_playlist(request, video_id, playlist_id):
    """Добавление видео в плейлист"""
    video = get_object_or_404(Video, id=video_id)
    playlist = get_object_or_404(Playlist, id=playlist_id, creator=request.user)
    
    # Проверяем, не добавлено ли уже видео
    if not PlaylistVideo.objects.filter(playlist=playlist, video=video).exists():
        # Определяем позицию
        max_position = PlaylistVideo.objects.filter(playlist=playlist).aggregate(
            max_pos=Max('position')
        )['max_pos'] or 0
        
        PlaylistVideo.objects.create(
            playlist=playlist,
            video=video,
            position=max_position + 1
        )
        
        messages.success(request, f'Видео добавлено в плейлист "{playlist.name}"')
    else:
        messages.warning(request, 'Видео уже есть в этом плейлисте')
    
    return redirect('video_detail', slug=video.slug)


@login_required
def notifications(request):
    """Страница уведомлений"""
    notifications_list = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    
    # Пагинация
    paginator = Paginator(notifications_list, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'notifications': page_obj,
    }
    
    return render(request, 'accounts/notifications.html', context)


@login_required
@require_POST
def mark_notification_read(request, notification_id):
    """Отметить уведомление как прочитанное"""
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.mark_as_read()
    return JsonResponse({'status': 'success'})


@login_required
@require_POST
def mark_all_notifications_read(request):
    """Отметить все уведомления как прочитанные"""
    Notification.objects.filter(recipient=request.user, is_read=False).update(
        is_read=True,
        read_at=timezone.now()
    )
    return JsonResponse({'status': 'success'})


@login_required
def watch_history(request):
    """История просмотров"""
    history = WatchHistory.objects.filter(user=request.user).order_by('-started_at')
    
    # Пагинация
    paginator = Paginator(history, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'history': page_obj,
    }
    
    return render(request, 'accounts/watch_history.html', context)


@login_required
def liked_videos(request):
    """Любимые видео"""
    liked_videos = Video.objects.filter(likes=request.user, is_public=True).order_by('-created_at')
    
    # Пагинация
    paginator = Paginator(liked_videos, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'videos': page_obj,
    }
    
    return render(request, 'accounts/liked_videos.html', context)


@login_required
def channel_analytics(request):
    """Аналитика канала"""
    user = request.user
    
    # Статистика видео
    videos = Video.objects.filter(author=user)
    total_views = sum(video.views for video in videos)
    total_likes = sum(video.likes.count() for video in videos)
    total_comments = sum(video.comments.count() for video in videos)
    
    # Топ видео по просмотрам
    top_videos = videos.order_by('-views')[:10]
    
    # Статистика по месяцам (последние 12 месяцев)
    monthly_stats = []
    for i in range(12):
        month_start = timezone.now() - timedelta(days=30*i)
        month_end = month_start + timedelta(days=30)
        
        month_videos = videos.filter(created_at__range=[month_start, month_end])
        month_views = sum(video.views for video in month_videos)
        month_likes = sum(video.likes.count() for video in month_videos)
        
        monthly_stats.append({
            'month': month_start.strftime('%B %Y'),
            'views': month_views,
            'likes': month_likes,
            'videos': month_videos.count(),
        })
    
    context = {
        'total_videos': videos.count(),
        'total_views': total_views,
        'total_likes': total_likes,
        'total_comments': total_comments,
        'top_videos': top_videos,
        'monthly_stats': monthly_stats,
        'subscribers_count': Subscription.objects.filter(channel=user).count(),
    }
    
    return render(request, 'accounts/channel_analytics.html', context)
