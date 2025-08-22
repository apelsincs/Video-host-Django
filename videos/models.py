from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.text import slugify
import uuid


class Category(models.Model):
    """Модель категории видео"""
    name = models.CharField(max_length=100, verbose_name="Название")
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True, verbose_name="Описание")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Video(models.Model):
    """Модель видео"""
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True, verbose_name="Описание")
    video_file = models.FileField(upload_to='videos/', verbose_name="Видео файл")
    thumbnail = models.ImageField(upload_to='thumbnails/', blank=True, null=True, verbose_name="Превью")
    duration = models.DurationField(blank=True, null=True, verbose_name="Длительность")
    
    # Метаданные
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='videos', verbose_name="Категория")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='videos', verbose_name="Автор")
    views = models.PositiveIntegerField(default=0, verbose_name="Просмотры")
    likes = models.ManyToManyField(User, related_name='liked_videos', blank=True, verbose_name="Лайки")
    dislikes = models.ManyToManyField(User, related_name='disliked_videos', blank=True, verbose_name="Дизлайки")
    
    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    published_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата публикации")
    
    # Статус
    is_public = models.BooleanField(default=True, verbose_name="Публичное видео")
    is_featured = models.BooleanField(default=False, verbose_name="Рекомендуемое")
    
    class Meta:
        verbose_name = "Видео"
        verbose_name_plural = "Видео"
        ordering = ['-published_at']
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        if not self.slug:
            # Создаем уникальный slug
            base_slug = slugify(self.title)
            unique_slug = base_slug
            counter = 1
            while Video.objects.filter(slug=unique_slug).exists():
                unique_slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('video_detail', kwargs={'slug': self.slug})
    
    def get_likes_count(self):
        """Возвращает количество лайков"""
        return self.likes.count()
    
    def get_dislikes_count(self):
        """Возвращает количество дизлайков"""
        return self.dislikes.count()
    
    def get_comments_count(self):
        """Возвращает количество комментариев"""
        return self.comments.count()
    
    def increment_views(self):
        """Увеличивает счетчик просмотров"""
        self.views += 1
        self.save(update_fields=['views'])


class Comment(models.Model):
    """Модель комментария к видео"""
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='comments', verbose_name="Видео")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments', verbose_name="Автор")
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies', verbose_name="Родительский комментарий")
    
    content = models.TextField(verbose_name="Содержание")
    likes = models.ManyToManyField(User, related_name='liked_comments', blank=True, verbose_name="Лайки")
    dislikes = models.ManyToManyField(User, related_name='disliked_comments', blank=True, verbose_name="Дизлайки")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Комментарий от {self.author.username} к {self.video.title}"
    
    def get_likes_count(self):
        """Возвращает количество лайков"""
        return self.likes.count()
    
    def get_dislikes_count(self):
        """Возвращает количество дизлайков"""
        return self.dislikes.count()
    
    def is_reply(self):
        """Проверяет, является ли комментарий ответом"""
        return self.parent is not None


class VideoView(models.Model):
    """Модель для отслеживания просмотров видео"""
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='video_views', verbose_name="Видео")
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='video_views', verbose_name="Пользователь")
    ip_address = models.GenericIPAddressField(verbose_name="IP адрес")
    session_key = models.CharField(max_length=40, blank=True, verbose_name="Ключ сессии")
    viewed_at = models.DateTimeField(auto_now_add=True, verbose_name="Время просмотра")
    watch_duration = models.DurationField(blank=True, null=True, verbose_name="Время просмотра")
    
    class Meta:
        verbose_name = "Просмотр видео"
        verbose_name_plural = "Просмотры видео"
        ordering = ['-viewed_at']
        unique_together = ['video', 'ip_address', 'session_key']
    
    def __str__(self):
        return f"Просмотр {self.video.title} в {self.viewed_at}"


class UserProfile(models.Model):
    """Расширенный профиль пользователя"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', verbose_name="Пользователь")
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name="Аватар")
    bio = models.TextField(blank=True, verbose_name="О себе")
    channel_name = models.CharField(max_length=100, blank=True, verbose_name="Название канала")
    subscribers = models.ManyToManyField(User, related_name='channel_subscribers', blank=True, verbose_name="Подписчики")
    
    # Статистика
    total_views = models.PositiveIntegerField(default=0, verbose_name="Общее количество просмотров")
    total_likes = models.PositiveIntegerField(default=0, verbose_name="Общее количество лайков")
    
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
