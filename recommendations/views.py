from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.paginator import Paginator

from .services import RecommendationEngine, AnalyticsService
from .models import UserPreference, CategoryPreference
from videos.models import Category


@login_required
def recommendations_view(request):
    """Страница с рекомендациями"""
    algorithm = request.GET.get('algorithm', 'hybrid')
    limit = int(request.GET.get('limit', 20))
    
    engine = RecommendationEngine(request.user)
    recommendations = engine.get_recommendations(algorithm=algorithm, limit=limit)
    
    # Пагинация
    paginator = Paginator(recommendations, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'recommendations': page_obj,
        'algorithm': algorithm,
        'available_algorithms': [
            ('hybrid', 'Гибридные'),
            ('content_based', 'Контент-ориентированные'),
            ('collaborative', 'Коллаборативная фильтрация'),
            ('popularity', 'По популярности'),
            ('category_based', 'По категориям'),
        ]
    }
    
    return render(request, 'recommendations/recommendations.html', context)


@login_required
def get_recommendations_api(request):
    """API для получения рекомендаций"""
    algorithm = request.GET.get('algorithm', 'hybrid')
    limit = int(request.GET.get('limit', 10))
    
    engine = RecommendationEngine(request.user)
    recommendations = engine.get_recommendations(algorithm=algorithm, limit=limit)
    
    data = []
    for video in recommendations:
        data.append({
            'id': video.id,
            'title': video.title,
            'slug': video.slug,
            'thumbnail': video.thumbnail.url if video.thumbnail else None,
            'author': video.author.username,
            'views': video.views,
            'likes': video.likes.count(),
            'duration': str(video.duration) if video.duration else None,
            'created_at': video.created_at.isoformat(),
        })
    
    return JsonResponse({'recommendations': data})


@login_required
def preferences_view(request):
    """Страница настроек предпочтений"""
    try:
        preferences = UserPreference.objects.get(user=request.user)
    except UserPreference.DoesNotExist:
        preferences = UserPreference.objects.create(user=request.user)
    
    # Получаем предпочтения по категориям
    category_preferences = CategoryPreference.objects.filter(user=request.user)
    
    # Получаем все категории
    categories = Category.objects.all()
    
    context = {
        'preferences': preferences,
        'category_preferences': category_preferences,
        'categories': categories,
    }
    
    return render(request, 'recommendations/preferences.html', context)


@login_required
@require_POST
def update_preferences(request):
    """Обновление предпочтений пользователя"""
    try:
        preferences = UserPreference.objects.get(user=request.user)
    except UserPreference.DoesNotExist:
        preferences = UserPreference.objects.create(user=request.user)
    
    # Обновляем веса категорий
    category_weights = {
        'entertainment_weight': request.POST.get('entertainment_weight', 0.5),
        'education_weight': request.POST.get('education_weight', 0.5),
        'music_weight': request.POST.get('music_weight', 0.5),
        'gaming_weight': request.POST.get('gaming_weight', 0.5),
        'news_weight': request.POST.get('news_weight', 0.5),
        'sports_weight': request.POST.get('sports_weight', 0.5),
    }
    
    for field, value in category_weights.items():
        try:
            setattr(preferences, field, float(value))
        except (ValueError, TypeError):
            pass
    
    # Обновляем предпочтения по длительности
    duration_weights = {
        'short_video_preference': request.POST.get('short_video_preference', 0.5),
        'medium_video_preference': request.POST.get('medium_video_preference', 0.5),
        'long_video_preference': request.POST.get('long_video_preference', 0.5),
    }
    
    for field, value in duration_weights.items():
        try:
            setattr(preferences, field, float(value))
        except (ValueError, TypeError):
            pass
    
    preferences.save()
    
    # Обновляем предпочтения по категориям
    categories = Category.objects.all()
    for category in categories:
        weight = request.POST.get(f'category_{category.id}', 0.5)
        try:
            weight = float(weight)
        except (ValueError, TypeError):
            weight = 0.5
        
        category_pref, created = CategoryPreference.objects.get_or_create(
            user=request.user,
            category=category,
            defaults={'preference_score': weight}
        )
        
        if not created:
            category_pref.preference_score = weight
            category_pref.save()
    
    messages.success(request, 'Предпочтения успешно обновлены!')
    return redirect('recommendations:preferences')


@login_required
def analytics_view(request):
    """Страница аналитики"""
    analytics = AnalyticsService.get_user_analytics(request.user)
    
    # Получаем статистику по категориям
    category_stats = CategoryPreference.objects.filter(user=request.user).select_related('category')
    
    # Получаем топ видео пользователя
    from videos.models import Video
    top_videos = Video.objects.filter(author=request.user).order_by('-views')[:10]
    
    context = {
        'analytics': analytics,
        'category_stats': category_stats,
        'top_videos': top_videos,
    }
    
    return render(request, 'recommendations/analytics.html', context)


@login_required
def get_analytics_api(request):
    """API для получения аналитики"""
    analytics = AnalyticsService.get_user_analytics(request.user)
    
    # Форматируем данные для JSON
    data = {
        'total_views': analytics.get('total_views', 0),
        'total_watch_time': str(analytics.get('total_watch_time', 0)),
        'favorite_categories': [
            {
                'name': cat.name,
                'view_count': cat.view_count
            } for cat in analytics.get('favorite_categories', [])
        ],
        'favorite_authors': [
            {
                'username': author.username,
                'view_count': author.view_count
            } for author in analytics.get('favorite_authors', [])
        ]
    }
    
    return JsonResponse(data)
