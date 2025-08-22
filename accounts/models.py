from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """Расширенный профиль пользователя"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_profile', verbose_name="Пользователь")
    
    # Основная информация
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name="Аватар")
    bio = models.TextField(blank=True, verbose_name="О себе")
    channel_name = models.CharField(max_length=100, blank=True, verbose_name="Название канала")
    channel_description = models.TextField(blank=True, verbose_name="Описание канала")
    
    # Социальные сети
    website = models.URLField(blank=True, verbose_name="Веб-сайт")
    twitter = models.URLField(blank=True, verbose_name="Twitter")
    instagram = models.URLField(blank=True, verbose_name="Instagram")
    facebook = models.URLField(blank=True, verbose_name="Facebook")
    
    # Настройки приватности
    is_public = models.BooleanField(default=True, verbose_name="Публичный профиль")
    show_subscribers = models.BooleanField(default=True, verbose_name="Показывать подписчиков")
    allow_comments = models.BooleanField(default=True, verbose_name="Разрешить комментарии")
    
    # Статистика
    total_views = models.PositiveIntegerField(default=0, verbose_name="Общее количество просмотров")
    total_likes = models.PositiveIntegerField(default=0, verbose_name="Общее количество лайков")
    total_subscribers = models.PositiveIntegerField(default=0, verbose_name="Количество подписчиков")
    
    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"
    
    def __str__(self):
        return f"Профиль {self.user.username}"
    
    def get_subscribers_count(self):
        """Возвращает количество подписчиков"""
        return self.subscribers.count()
    
    def get_videos_count(self):
        """Возвращает количество видео пользователя"""
        return self.user.videos.count()
    
    def get_total_watch_time(self):
        """Возвращает общее время просмотра всех видео пользователя"""
        from videos.models import VideoView
        return VideoView.objects.filter(video__author=self.user).aggregate(
            total_time=models.Sum('watch_duration')
        )['total_time'] or 0


class Subscription(models.Model):
    """Модель подписки на канал"""
    subscriber = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_subscriptions', verbose_name="Подписчик")
    channel = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscribers', verbose_name="Канал")
    
    # Настройки уведомлений
    notifications_enabled = models.BooleanField(default=True, verbose_name="Включены уведомления")
    email_notifications = models.BooleanField(default=True, verbose_name="Email уведомления")
    
    # Временные метки
    subscribed_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата подписки")
    
    class Meta:
        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"
        unique_together = ['subscriber', 'channel']
        ordering = ['-subscribed_at']
    
    def __str__(self):
        return f"{self.subscriber.username} подписан на {self.channel.username}"


class Playlist(models.Model):
    """Модель плейлиста"""
    name = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='playlists', verbose_name="Создатель")
    
    # Настройки приватности
    is_public = models.BooleanField(default=True, verbose_name="Публичный плейлист")
    is_featured = models.BooleanField(default=False, verbose_name="Рекомендуемый")
    
    # Статистика
    views = models.PositiveIntegerField(default=0, verbose_name="Просмотры")
    likes = models.ManyToManyField(User, related_name='liked_playlists', blank=True, verbose_name="Лайки")
    
    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Плейлист"
        verbose_name_plural = "Плейлисты"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} от {self.creator.username}"
    
    def get_videos_count(self):
        """Возвращает количество видео в плейлисте"""
        return self.playlist_videos.count()
    
    def get_total_duration(self):
        """Возвращает общую длительность плейлиста"""
        from videos.models import Video
        videos = Video.objects.filter(playlist_videos__playlist=self)
        total_duration = sum((video.duration or 0 for video in videos), 0)
        return total_duration


class PlaylistVideo(models.Model):
    """Модель связи плейлиста и видео"""
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, related_name='playlist_videos', verbose_name="Плейлист")
    video = models.ForeignKey('videos.Video', on_delete=models.CASCADE, related_name='playlists', verbose_name="Видео")
    position = models.PositiveIntegerField(verbose_name="Позиция в плейлисте")
    added_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")
    
    class Meta:
        verbose_name = "Видео в плейлисте"
        verbose_name_plural = "Видео в плейлистах"
        unique_together = ['playlist', 'video']
        ordering = ['position']
    
    def __str__(self):
        return f"{self.video.title} в {self.playlist.name}"


class UserActivity(models.Model):
    """Модель активности пользователя"""
    ACTIVITY_TYPES = [
        ('video_upload', 'Загрузка видео'),
        ('video_like', 'Лайк видео'),
        ('video_comment', 'Комментарий к видео'),
        ('subscription', 'Подписка на канал'),
        ('playlist_create', 'Создание плейлиста'),
        ('playlist_add', 'Добавление в плейлист'),
        ('video_share', 'Поделиться видео'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activities', verbose_name="Пользователь")
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_TYPES, verbose_name="Тип активности")
    
    # Связанные объекты
    video = models.ForeignKey('videos.Video', on_delete=models.CASCADE, null=True, blank=True, verbose_name="Видео")
    comment = models.ForeignKey('videos.Comment', on_delete=models.CASCADE, null=True, blank=True, verbose_name="Комментарий")
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Плейлист")
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='targeted_activities', verbose_name="Целевой пользователь")
    
    # Дополнительные данные
    description = models.CharField(max_length=255, blank=True, verbose_name="Описание")
    
    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата активности")
    
    class Meta:
        verbose_name = "Активность пользователя"
        verbose_name_plural = "Активности пользователей"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.get_activity_type_display()}"


class Notification(models.Model):
    """Модель уведомлений"""
    NOTIFICATION_TYPES = [
        ('new_video', 'Новое видео'),
        ('new_comment', 'Новый комментарий'),
        ('new_like', 'Новый лайк'),
        ('new_subscriber', 'Новый подписчик'),
        ('video_mention', 'Упоминание в видео'),
        ('comment_reply', 'Ответ на комментарий'),
    ]
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name="Получатель")
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, verbose_name="Тип уведомления")
    
    # Связанные объекты
    sender = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='sent_notifications', verbose_name="Отправитель")
    video = models.ForeignKey('videos.Video', on_delete=models.CASCADE, null=True, blank=True, verbose_name="Видео")
    comment = models.ForeignKey('videos.Comment', on_delete=models.CASCADE, null=True, blank=True, verbose_name="Комментарий")
    
    # Содержание уведомления
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    message = models.TextField(verbose_name="Сообщение")
    
    # Статус
    is_read = models.BooleanField(default=False, verbose_name="Прочитано")
    is_email_sent = models.BooleanField(default=False, verbose_name="Email отправлен")
    
    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    read_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата прочтения")
    
    class Meta:
        verbose_name = "Уведомление"
        verbose_name_plural = "Уведомления"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Уведомление для {self.recipient.username}: {self.title}"
    
    def mark_as_read(self):
        """Отмечает уведомление как прочитанное"""
        from django.utils import timezone
        self.is_read = True
        self.read_at = timezone.now()
        self.save()


# Сигналы для автоматического создания профиля пользователя
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Создает профиль пользователя при регистрации"""
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Сохраняет профиль пользователя"""
    if hasattr(instance, 'user_profile'):
        instance.user_profile.save()
