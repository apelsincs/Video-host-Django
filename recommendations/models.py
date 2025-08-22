from django.db import models
from django.contrib.auth.models import User
from videos.models import Video, Category


class UserPreference(models.Model):
    """Модель пользовательских предпочтений для рекомендаций"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences', verbose_name="Пользователь")
    
    # Предпочтения по категориям (веса от 0 до 1)
    entertainment_weight = models.FloatField(default=0.5, verbose_name="Вес развлекательного контента")
    education_weight = models.FloatField(default=0.5, verbose_name="Вес образовательного контента")
    music_weight = models.FloatField(default=0.5, verbose_name="Вес музыкального контента")
    gaming_weight = models.FloatField(default=0.5, verbose_name="Вес игрового контента")
    news_weight = models.FloatField(default=0.5, verbose_name="Вес новостного контента")
    sports_weight = models.FloatField(default=0.5, verbose_name="Вес спортивного контента")
    
    # Предпочтения по длительности видео
    short_video_preference = models.FloatField(default=0.5, verbose_name="Предпочтение коротких видео")
    medium_video_preference = models.FloatField(default=0.5, verbose_name="Предпочтение средних видео")
    long_video_preference = models.FloatField(default=0.5, verbose_name="Предпочтение длинных видео")
    
    # Временные предпочтения
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Пользовательские предпочтения"
        verbose_name_plural = "Пользовательские предпочтения"
    
    def __str__(self):
        return f"Предпочтения {self.user.username}"
    
    def get_category_weights(self):
        """Возвращает словарь весов категорий"""
        return {
            'entertainment': self.entertainment_weight,
            'education': self.education_weight,
            'music': self.music_weight,
            'gaming': self.gaming_weight,
            'news': self.news_weight,
            'sports': self.sports_weight,
        }
    
    def get_duration_weights(self):
        """Возвращает словарь весов по длительности"""
        return {
            'short': self.short_video_preference,
            'medium': self.medium_video_preference,
            'long': self.long_video_preference,
        }


class WatchHistory(models.Model):
    """Модель истории просмотров для анализа поведения пользователя"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='watch_history', verbose_name="Пользователь")
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='watch_history', verbose_name="Видео")
    
    # Метаданные просмотра
    watch_duration = models.DurationField(verbose_name="Время просмотра")
    completion_rate = models.FloatField(verbose_name="Процент просмотра")  # 0.0 - 1.0
    liked = models.BooleanField(null=True, blank=True, verbose_name="Понравилось")
    shared = models.BooleanField(default=False, verbose_name="Поделился")
    commented = models.BooleanField(default=False, verbose_name="Прокомментировал")
    
    # Временные метки
    started_at = models.DateTimeField(auto_now_add=True, verbose_name="Время начала просмотра")
    finished_at = models.DateTimeField(auto_now_add=True, verbose_name="Время окончания просмотра")
    
    class Meta:
        verbose_name = "История просмотров"
        verbose_name_plural = "История просмотров"
        ordering = ['-started_at']
        unique_together = ['user', 'video']
    
    def __str__(self):
        return f"{self.user.username} смотрел {self.video.title}"
    
    def get_engagement_score(self):
        """Вычисляет оценку вовлеченности пользователя"""
        score = self.completion_rate
        
        if self.liked:
            score += 0.2
        if self.shared:
            score += 0.3
        if self.commented:
            score += 0.3
            
        return min(score, 1.0)


class VideoRecommendation(models.Model):
    """Модель для хранения рекомендаций видео"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recommendations', verbose_name="Пользователь")
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='recommendations', verbose_name="Видео")
    
    # Оценка рекомендации
    score = models.FloatField(verbose_name="Оценка рекомендации")
    reason = models.CharField(max_length=200, blank=True, verbose_name="Причина рекомендации")
    
    # Статус
    is_shown = models.BooleanField(default=False, verbose_name="Показано пользователю")
    is_clicked = models.BooleanField(default=False, verbose_name="Кликнул пользователь")
    
    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    shown_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата показа")
    clicked_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата клика")
    
    class Meta:
        verbose_name = "Рекомендация видео"
        verbose_name_plural = "Рекомендации видео"
        ordering = ['-score']
        unique_together = ['user', 'video']
    
    def __str__(self):
        return f"Рекомендация {self.video.title} для {self.user.username} (оценка: {self.score})"


class CategoryPreference(models.Model):
    """Модель предпочтений пользователя по категориям"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='category_preferences', verbose_name="Пользователь")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='user_preferences', verbose_name="Категория")
    
    # Оценка предпочтения (0.0 - 1.0)
    preference_score = models.FloatField(default=0.5, verbose_name="Оценка предпочтения")
    
    # Статистика взаимодействия
    total_views = models.PositiveIntegerField(default=0, verbose_name="Общее количество просмотров")
    total_likes = models.PositiveIntegerField(default=0, verbose_name="Общее количество лайков")
    total_watch_time = models.DurationField(default=0, verbose_name="Общее время просмотра")
    
    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Предпочтение категории"
        verbose_name_plural = "Предпочтения категорий"
        unique_together = ['user', 'category']
        ordering = ['-preference_score']
    
    def __str__(self):
        return f"{self.user.username} - {self.category.name} (оценка: {self.preference_score})"
    
    def update_preference_score(self):
        """Обновляет оценку предпочтения на основе статистики"""
        if self.total_views > 0:
            like_rate = self.total_likes / self.total_views
            self.preference_score = min(like_rate + 0.3, 1.0)  # Базовый вес + влияние лайков
        self.save()


class CollaborativeFiltering(models.Model):
    """Модель для коллаборативной фильтрации"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='collaborative_data', verbose_name="Пользователь")
    similar_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='similar_to', verbose_name="Похожий пользователь")
    
    # Оценка схожести пользователей
    similarity_score = models.FloatField(verbose_name="Оценка схожести")
    
    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Коллаборативная фильтрация"
        verbose_name_plural = "Коллаборативная фильтрация"
        unique_together = ['user', 'similar_user']
        ordering = ['-similarity_score']
    
    def __str__(self):
        return f"{self.user.username} похож на {self.similar_user.username} (оценка: {self.similarity_score})"
