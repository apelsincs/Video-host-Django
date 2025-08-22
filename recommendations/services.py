import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from django.db.models import Q, Count, Avg, Sum
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import logging

from .models import (
    UserPreference, WatchHistory, VideoRecommendation, 
    CategoryPreference, CollaborativeFiltering
)
from videos.models import Video, Category, Comment

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """Движок рекомендательной системы"""
    
    def __init__(self, user=None):
        self.user = user
        self.recommendation_algorithms = {
            'content_based': self.content_based_recommendations,
            'collaborative': self.collaborative_filtering,
            'popularity': self.popularity_based_recommendations,
            'category_based': self.category_based_recommendations,
            'hybrid': self.hybrid_recommendations,
        }
    
    def get_recommendations(self, algorithm='hybrid', limit=20):
        """
        Получает рекомендации используя указанный алгоритм
        
        Args:
            algorithm (str): Алгоритм рекомендаций
            limit (int): Количество рекомендаций
            
        Returns:
            list: Список рекомендованных видео
        """
        if algorithm not in self.recommendation_algorithms:
            raise ValueError(f"Неизвестный алгоритм: {algorithm}")
        
        try:
            return self.recommendation_algorithms[algorithm](limit)
        except Exception as e:
            logger.error(f"Ошибка при получении рекомендаций: {e}")
            return self.popularity_based_recommendations(limit)
    
    def content_based_recommendations(self, limit=20):
        """
        Контент-ориентированные рекомендации на основе предпочтений пользователя
        """
        if not self.user or not self.user.is_authenticated:
            return self.popularity_based_recommendations(limit)
        
        # Получаем предпочтения пользователя
        try:
            preferences = UserPreference.objects.get(user=self.user)
        except UserPreference.DoesNotExist:
            return self.popularity_based_recommendations(limit)
        
        # Получаем историю просмотров
        watch_history = WatchHistory.objects.filter(user=self.user)
        
        # Создаем профиль пользователя на основе истории
        user_profile = self._create_user_profile(preferences, watch_history)
        
        # Получаем все видео
        videos = Video.objects.filter(is_public=True).select_related('category', 'author')
        
        # Вычисляем схожесть для каждого видео
        video_scores = []
        for video in videos:
            if video.author == self.user:  # Исключаем собственные видео
                continue
                
            score = self._calculate_content_similarity(video, user_profile)
            video_scores.append((video, score))
        
        # Сортируем по убыванию схожести
        video_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Возвращаем топ рекомендации
        recommended_videos = [video for video, score in video_scores[:limit]]
        
        # Сохраняем рекомендации в базу
        self._save_recommendations(recommended_videos, 'content_based')
        
        return recommended_videos
    
    def collaborative_filtering(self, limit=20):
        """
        Коллаборативная фильтрация на основе схожести пользователей
        """
        if not self.user or not self.user.is_authenticated:
            return self.popularity_based_recommendations(limit)
        
        # Находим похожих пользователей
        similar_users = self._find_similar_users()
        
        if not similar_users:
            return self.popularity_based_recommendations(limit)
        
        # Получаем видео, которые понравились похожим пользователям
        recommended_videos = []
        seen_videos = set()
        
        for similar_user, similarity_score in similar_users:
            # Получаем лайкнутые видео похожего пользователя
            liked_videos = Video.objects.filter(
                likes=similar_user,
                is_public=True
            ).exclude(author=self.user)
            
            for video in liked_videos:
                if video.id not in seen_videos:
                    seen_videos.add(video.id)
                    recommended_videos.append((video, similarity_score))
        
        # Сортируем по убыванию схожести
        recommended_videos.sort(key=lambda x: x[1], reverse=True)
        
        # Возвращаем топ рекомендации
        result = [video for video, score in recommended_videos[:limit]]
        
        # Сохраняем рекомендации в базу
        self._save_recommendations(result, 'collaborative')
        
        return result
    
    def popularity_based_recommendations(self, limit=20):
        """
        Рекомендации на основе популярности видео
        """
        # Получаем популярные видео по просмотрам и лайкам
        popular_videos = Video.objects.filter(
            is_public=True
        ).annotate(
            total_likes=Count('likes'),
            total_comments=Count('comments')
        ).order_by('-views', '-total_likes', '-total_comments')[:limit]
        
        return list(popular_videos)
    
    def category_based_recommendations(self, limit=20):
        """
        Рекомендации на основе предпочтений по категориям
        """
        if not self.user or not self.user.is_authenticated:
            return self.popularity_based_recommendations(limit)
        
        # Получаем предпочтения по категориям
        category_preferences = CategoryPreference.objects.filter(
            user=self.user
        ).order_by('-preference_score')
        
        if not category_preferences:
            return self.popularity_based_recommendations(limit)
        
        # Получаем видео из предпочитаемых категорий
        recommended_videos = []
        for pref in category_preferences:
            category_videos = Video.objects.filter(
                category=pref.category,
                is_public=True
            ).exclude(author=self.user).order_by('-views', '-likes')[:limit//len(category_preferences)]
            
            recommended_videos.extend(category_videos)
        
        return recommended_videos[:limit]
    
    def hybrid_recommendations(self, limit=20):
        """
        Гибридные рекомендации, комбинирующие несколько алгоритмов
        """
        if not self.user or not self.user.is_authenticated:
            return self.popularity_based_recommendations(limit)
        
        # Получаем рекомендации от разных алгоритмов
        content_based = self.content_based_recommendations(limit//2)
        collaborative = self.collaborative_filtering(limit//2)
        category_based = self.category_based_recommendations(limit//4)
        
        # Объединяем и ранжируем
        all_videos = {}
        
        # Добавляем content-based рекомендации
        for i, video in enumerate(content_based):
            all_videos[video.id] = all_videos.get(video.id, 0) + (limit//2 - i) * 2
        
        # Добавляем collaborative рекомендации
        for i, video in enumerate(collaborative):
            all_videos[video.id] = all_videos.get(video.id, 0) + (limit//2 - i) * 1.5
        
        # Добавляем category-based рекомендации
        for i, video in enumerate(category_based):
            all_videos[video.id] = all_videos.get(video.id, 0) + (limit//4 - i)
        
        # Сортируем по убыванию общего скора
        sorted_videos = sorted(all_videos.items(), key=lambda x: x[1], reverse=True)
        
        # Получаем видео по ID
        video_ids = [video_id for video_id, score in sorted_videos[:limit]]
        recommended_videos = Video.objects.filter(id__in=video_ids)
        
        # Сохраняем порядок
        id_to_video = {video.id: video for video in recommended_videos}
        result = [id_to_video[video_id] for video_id in video_ids if video_id in id_to_video]
        
        # Сохраняем рекомендации в базу
        self._save_recommendations(result, 'hybrid')
        
        return result
    
    def _create_user_profile(self, preferences, watch_history):
        """Создает профиль пользователя на основе предпочтений и истории"""
        profile = {
            'category_weights': preferences.get_category_weights(),
            'duration_weights': preferences.get_duration_weights(),
            'viewed_categories': {},
            'viewed_authors': {},
            'avg_watch_duration': timedelta(0),
            'total_views': watch_history.count(),
        }
        
        # Анализируем историю просмотров
        for watch in watch_history:
            video = watch.video
            
            # Категории
            category_name = video.category.name.lower()
            profile['viewed_categories'][category_name] = profile['viewed_categories'].get(category_name, 0) + 1
            
            # Авторы
            author_id = video.author.id
            profile['viewed_authors'][author_id] = profile['viewed_authors'].get(author_id, 0) + 1
            
            # Длительность просмотра
            profile['avg_watch_duration'] += watch.watch_duration
        
        if profile['total_views'] > 0:
            profile['avg_watch_duration'] = profile['avg_watch_duration'] / profile['total_views']
        
        return profile
    
    def _calculate_content_similarity(self, video, user_profile):
        """Вычисляет схожесть между видео и профилем пользователя"""
        score = 0.0
        
        # Схожесть по категории
        category_name = video.category.name.lower()
        category_weight = user_profile['category_weights'].get(category_name, 0.5)
        category_view_count = user_profile['viewed_categories'].get(category_name, 0)
        score += category_weight * (1 + category_view_count * 0.1)
        
        # Схожесть по автору
        author_view_count = user_profile['viewed_authors'].get(video.author.id, 0)
        score += author_view_count * 0.2
        
        # Схожесть по длительности
        if video.duration:
            duration_minutes = video.duration.total_seconds() / 60
            if duration_minutes < 5:
                duration_type = 'short'
            elif duration_minutes < 20:
                duration_type = 'medium'
            else:
                duration_type = 'long'
            
            duration_weight = user_profile['duration_weights'].get(duration_type, 0.5)
            score += duration_weight * 0.3
        
        # Популярность видео
        popularity_score = (video.views * 0.1 + video.likes.count() * 0.2 + video.comments.count() * 0.1)
        score += popularity_score * 0.1
        
        return score
    
    def _find_similar_users(self, limit=10):
        """Находит пользователей с похожими предпочтениями"""
        # Получаем историю просмотров текущего пользователя
        user_history = WatchHistory.objects.filter(user=self.user)
        user_liked_videos = set(user_history.filter(liked=True).values_list('video_id', flat=True))
        
        if not user_liked_videos:
            return []
        
        # Находим других пользователей, которые лайкнули те же видео
        similar_users = []
        
        for video_id in user_liked_videos:
            other_users = User.objects.filter(
                watch_history__video_id=video_id,
                watch_history__liked=True
            ).exclude(id=self.user.id)
            
            for other_user in other_users:
                other_liked_videos = set(
                    WatchHistory.objects.filter(
                        user=other_user,
                        liked=True
                    ).values_list('video_id', flat=True)
                )
                
                # Вычисляем схожесть (Jaccard similarity)
                intersection = len(user_liked_videos & other_liked_videos)
                union = len(user_liked_videos | other_liked_videos)
                
                if union > 0:
                    similarity = intersection / union
                    similar_users.append((other_user, similarity))
        
        # Сортируем по убыванию схожести и убираем дубликаты
        similar_users.sort(key=lambda x: x[1], reverse=True)
        seen_users = set()
        unique_similar_users = []
        
        for user, similarity in similar_users:
            if user.id not in seen_users:
                seen_users.add(user.id)
                unique_similar_users.append((user, similarity))
        
        return unique_similar_users[:limit]
    
    def _save_recommendations(self, videos, algorithm):
        """Сохраняет рекомендации в базу данных"""
        if not self.user or not self.user.is_authenticated:
            return
        
        # Удаляем старые рекомендации
        VideoRecommendation.objects.filter(user=self.user, reason__startswith=algorithm).delete()
        
        # Сохраняем новые рекомендации
        recommendations = []
        for i, video in enumerate(videos):
            score = 1.0 - (i / len(videos))  # Нормализуем скор
            recommendation = VideoRecommendation(
                user=self.user,
                video=video,
                score=score,
                reason=f"{algorithm}_recommendation"
            )
            recommendations.append(recommendation)
        
        VideoRecommendation.objects.bulk_create(recommendations)


class TrendingService:
    """Сервис для определения трендовых видео"""
    
    @staticmethod
    def get_trending_videos(period='week', limit=20):
        """
        Получает трендовые видео за указанный период
        
        Args:
            period (str): Период ('day', 'week', 'month')
            limit (int): Количество видео
            
        Returns:
            list: Список трендовых видео
        """
        now = timezone.now()
        
        if period == 'day':
            start_date = now - timedelta(days=1)
        elif period == 'week':
            start_date = now - timedelta(weeks=1)
        elif period == 'month':
            start_date = now - timedelta(days=30)
        else:
            start_date = now - timedelta(weeks=1)
        
        # Получаем видео с высокой активностью за период
        trending_videos = Video.objects.filter(
            is_public=True,
            created_at__gte=start_date
        ).annotate(
            recent_views=Count('video_views', filter=Q(video_views__viewed_at__gte=start_date)),
            recent_likes=Count('likes', filter=Q(likes__date_joined__gte=start_date)),
            recent_comments=Count('comments', filter=Q(comments__created_at__gte=start_date))
        ).order_by('-recent_views', '-recent_likes', '-recent_comments')[:limit]
        
        return list(trending_videos)


class AnalyticsService:
    """Сервис для аналитики и статистики"""
    
    @staticmethod
    def get_user_analytics(user):
        """Получает аналитику для пользователя"""
        if not user.is_authenticated:
            return {}
        
        # Статистика просмотров
        total_views = WatchHistory.objects.filter(user=user).count()
        total_watch_time = WatchHistory.objects.filter(user=user).aggregate(
            total_time=Sum('watch_duration')
        )['total_time'] or timedelta(0)
        
        # Любимые категории
        favorite_categories = Category.objects.filter(
            videos__watch_history__user=user
        ).annotate(
            view_count=Count('videos__watch_history', filter=Q(videos__watch_history__user=user))
        ).order_by('-view_count')[:5]
        
        # Любимые авторы
        favorite_authors = User.objects.filter(
            videos__watch_history__user=user
        ).annotate(
            view_count=Count('videos__watch_history', filter=Q(videos__watch_history__user=user))
        ).order_by('-view_count')[:5]
        
        return {
            'total_views': total_views,
            'total_watch_time': total_watch_time,
            'favorite_categories': favorite_categories,
            'favorite_authors': favorite_authors,
        }
    
    @staticmethod
    def get_video_analytics(video):
        """Получает аналитику для видео"""
        # Статистика просмотров
        total_views = video.views
        unique_viewers = video.video_views.values('user').distinct().count()
        
        # Статистика взаимодействий
        total_likes = video.likes.count()
        total_dislikes = video.dislikes.count()
        total_comments = video.comments.count()
        
        # Среднее время просмотра
        avg_watch_time = video.video_views.aggregate(
            avg_time=Avg('watch_duration')
        )['avg_time']
        
        # Процент завершения просмотра
        completion_rate = video.watch_history.aggregate(
            avg_completion=Avg('completion_rate')
        )['avg_completion'] or 0
        
        return {
            'total_views': total_views,
            'unique_viewers': unique_viewers,
            'total_likes': total_likes,
            'total_dislikes': total_dislikes,
            'total_comments': total_comments,
            'avg_watch_time': avg_watch_time,
            'completion_rate': completion_rate,
            'engagement_rate': (total_likes + total_comments) / max(total_views, 1) * 100,
        }
