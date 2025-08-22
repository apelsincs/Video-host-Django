from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.db.models import Q, Count
from django.utils import timezone
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
import json

from .models import Video, Category, Comment, VideoView, UserProfile
from .forms import VideoUploadForm, CommentForm
from recommendations.services import RecommendationEngine, TrendingService, AnalyticsService
from recommendations.models import WatchHistory
from datetime import timedelta


class HomeView(ListView):
    """Главная страница с рекомендациями"""
    model = Video
    template_name = 'videos/home.html'
    context_object_name = 'videos'
    paginate_by = 20
    
    def get_queryset(self):
        """Получает видео для главной страницы"""
        if self.request.user.is_authenticated:
            # Для авторизованных пользователей показываем рекомендации
            engine = RecommendationEngine(self.request.user)
            return engine.get_recommendations(limit=50)
        else:
            # Для неавторизованных показываем популярные видео
            return Video.objects.filter(is_public=True).order_by('-views', '-likes')[:50]
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Добавляем трендовые видео
        trending_service = TrendingService()
        context['trending_videos'] = trending_service.get_trending_videos(limit=10)
        
        # Добавляем категории
        context['categories'] = Category.objects.all()[:10]
        
        # Добавляем рекомендуемые видео для авторизованных пользователей
        if self.request.user.is_authenticated:
            engine = RecommendationEngine(self.request.user)
            context['recommended_videos'] = engine.get_recommendations(algorithm='hybrid', limit=10)
        
        return context


class VideoDetailView(DetailView):
    """Детальная страница видео"""
    model = Video
    template_name = 'videos/video_detail.html'
    context_object_name = 'video'
    
    def get_object(self, queryset=None):
        """Получает видео по slug"""
        return get_object_or_404(Video, slug=self.kwargs['slug'], is_public=True)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        video = self.object
        
        # Увеличиваем счетчик просмотров
        if self.request.user.is_authenticated:
            video.increment_views()
            
            # Записываем просмотр в историю
            VideoView.objects.get_or_create(
                video=video,
                user=self.request.user,
                defaults={
                    'ip_address': self.request.META.get('REMOTE_ADDR', ''),
                    'session_key': self.request.session.session_key or '',
                }
            )
        
        # Получаем комментарии
        comments = video.comments.filter(parent=None).order_by('-created_at')
        context['comments'] = comments
        context['comment_form'] = CommentForm()
        
        # Получаем похожие видео
        similar_videos = Video.objects.filter(
            category=video.category,
            is_public=True
        ).exclude(id=video.id).order_by('-views')[:6]
        context['similar_videos'] = similar_videos
        
        # Получаем аналитику для автора
        if video.author == self.request.user:
            analytics = AnalyticsService.get_video_analytics(video)
            context['analytics'] = analytics
        
        return context


class VideoUploadView(LoginRequiredMixin, CreateView):
    """Загрузка нового видео"""
    model = Video
    form_class = VideoUploadForm
    template_name = 'videos/video_upload.html'
    success_url = reverse_lazy('home')
    
    def form_valid(self, form):
        """Сохраняет видео с автором"""
        form.instance.author = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, 'Видео успешно загружено!')
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        return context


class VideoUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование видео"""
    model = Video
    form_class = VideoUploadForm
    template_name = 'videos/video_update.html'
    
    def test_func(self):
        """Проверяет, является ли пользователь автором видео"""
        video = self.get_object()
        return self.request.user == video.author
    
    def get_success_url(self):
        return reverse_lazy('video_detail', kwargs={'slug': self.object.slug})


class VideoDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление видео"""
    model = Video
    template_name = 'videos/video_delete.html'
    success_url = reverse_lazy('home')
    
    def test_func(self):
        """Проверяет, является ли пользователь автором видео"""
        video = self.get_object()
        return self.request.user == video.author


class CategoryView(ListView):
    """Страница категории"""
    model = Video
    template_name = 'videos/category.html'
    context_object_name = 'videos'
    paginate_by = 20
    
    def get_queryset(self):
        """Получает видео из указанной категории"""
        self.category = get_object_or_404(Category, slug=self.kwargs['slug'])
        return Video.objects.filter(
            category=self.category,
            is_public=True
        ).order_by('-views', '-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context


class SearchView(ListView):
    """Поиск видео"""
    model = Video
    template_name = 'videos/search.html'
    context_object_name = 'videos'
    paginate_by = 20
    
    def get_queryset(self):
        """Выполняет поиск по запросу"""
        query = self.request.GET.get('q', '')
        if query:
            return Video.objects.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(author__username__icontains=query) |
                Q(category__name__icontains=query),
                is_public=True
            ).order_by('-views', '-created_at')
        return Video.objects.none()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '')
        return context


@login_required
@require_POST
def like_video(request, video_id):
    """Лайк/дизлайк видео"""
    video = get_object_or_404(Video, id=video_id)
    action = request.POST.get('action')
    
    if action == 'like':
        if request.user in video.likes.all():
            video.likes.remove(request.user)
            liked = False
        else:
            video.likes.add(request.user)
            video.dislikes.remove(request.user)
            liked = True
    elif action == 'dislike':
        if request.user in video.dislikes.all():
            video.dislikes.remove(request.user)
            disliked = False
        else:
            video.dislikes.add(request.user)
            video.likes.remove(request.user)
            disliked = True
    
    return JsonResponse({
        'likes_count': video.likes.count(),
        'dislikes_count': video.dislikes.count(),
        'liked': request.user in video.likes.all(),
        'disliked': request.user in video.dislikes.all(),
    })


@login_required
@require_POST
def add_comment(request, video_id):
    """Добавление комментария"""
    video = get_object_or_404(Video, id=video_id)
    form = CommentForm(request.POST)
    
    if form.is_valid():
        comment = form.save(commit=False)
        comment.video = video
        comment.author = request.user
        comment.save()
        
        messages.success(request, 'Комментарий добавлен!')
    else:
        messages.error(request, 'Ошибка при добавлении комментария.')
    
    return redirect('video_detail', slug=video.slug)


@login_required
@require_POST
def like_comment(request, comment_id):
    """Лайк/дизлайк комментария"""
    comment = get_object_or_404(Comment, id=comment_id)
    action = request.POST.get('action')
    
    if action == 'like':
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            liked = False
        else:
            comment.likes.add(request.user)
            comment.dislikes.remove(request.user)
            liked = True
    elif action == 'dislike':
        if request.user in comment.dislikes.all():
            comment.dislikes.remove(request.user)
            disliked = False
        else:
            comment.dislikes.add(request.user)
            comment.likes.remove(request.user)
            disliked = True
    
    return JsonResponse({
        'likes_count': comment.likes.count(),
        'dislikes_count': comment.dislikes.count(),
        'liked': request.user in comment.likes.all(),
        'disliked': request.user in comment.dislikes.all(),
    })


@login_required
def user_videos(request, username):
    """Страница с видео пользователя"""
    user = get_object_or_404(User, username=username)
    videos = Video.objects.filter(author=user, is_public=True).order_by('-created_at')
    
    # Пагинация
    paginator = Paginator(videos, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'profile_user': user,
        'videos': page_obj,
        'total_videos': videos.count(),
        'total_views': sum(video.views for video in videos),
        'total_likes': sum(video.likes.count() for video in videos),
    }
    
    return render(request, 'videos/user_videos.html', context)


@login_required
def trending_videos(request):
    """Страница трендовых видео"""
    period = request.GET.get('period', 'week')
    trending_service = TrendingService()
    videos = trending_service.get_trending_videos(period=period, limit=50)
    
    # Пагинация
    paginator = Paginator(videos, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'videos': page_obj,
        'period': period,
    }
    
    return render(request, 'videos/trending.html', context)


@login_required
def my_videos(request):
    """Мои видео"""
    videos = Video.objects.filter(author=request.user).order_by('-created_at')
    
    # Пагинация
    paginator = Paginator(videos, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'videos': page_obj,
        'total_videos': videos.count(),
        'total_views': sum(video.views for video in videos),
        'total_likes': sum(video.likes.count() for video in videos),
    }
    
    return render(request, 'videos/my_videos.html', context)


@csrf_exempt
def track_watch_progress(request, video_id):
    """Отслеживание прогресса просмотра"""
    if request.method == 'POST' and request.user.is_authenticated:
        try:
            data = json.loads(request.body)
            video = get_object_or_404(Video, id=video_id)
            
            # Обновляем или создаем запись о просмотре
            watch_history, created = WatchHistory.objects.get_or_create(
                user=request.user,
                video=video,
                defaults={
                    'watch_duration': timedelta(seconds=data.get('duration', 0)),
                    'completion_rate': data.get('completion_rate', 0),
                    'liked': data.get('liked'),
                }
            )
            
            if not created:
                watch_history.watch_duration = timedelta(seconds=data.get('duration', 0))
                watch_history.completion_rate = data.get('completion_rate', 0)
                watch_history.liked = data.get('liked')
                watch_history.save()
            
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request'})


def video_embed(request, video_id):
    """Встраивание видео для внешних сайтов"""
    video = get_object_or_404(Video, id=video_id, is_public=True)
    return render(request, 'videos/video_embed.html', {'video': video})
