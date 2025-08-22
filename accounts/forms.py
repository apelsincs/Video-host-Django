from django import forms
from django.contrib.auth.models import User
from .models import UserProfile, Playlist


class UserProfileForm(forms.ModelForm):
    """Форма для редактирования профиля пользователя"""
    
    class Meta:
        model = UserProfile
        fields = [
            'avatar', 'bio', 'channel_name', 'channel_description',
            'website', 'twitter', 'instagram', 'facebook',
            'is_public', 'show_subscribers', 'allow_comments'
        ]
        widgets = {
            'avatar': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Расскажите о себе...'
            }),
            'channel_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название вашего канала'
            }),
            'channel_description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Описание канала'
            }),
            'website': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://example.com'
            }),
            'twitter': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://twitter.com/username'
            }),
            'instagram': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://instagram.com/username'
            }),
            'facebook': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://facebook.com/username'
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'show_subscribers': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'allow_comments': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
    
    def clean_avatar(self):
        """Валидация аватара"""
        avatar = self.cleaned_data.get('avatar')
        
        if avatar:
            # Проверяем размер файла (5MB)
            if avatar.size > 5 * 1024 * 1024:
                raise forms.ValidationError('Размер изображения не должен превышать 5MB')
            
            # Проверяем расширение файла
            allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif']
            file_extension = avatar.name.lower()
            
            if not any(file_extension.endswith(ext) for ext in allowed_extensions):
                raise forms.ValidationError(
                    'Поддерживаются только следующие форматы: ' + 
                    ', '.join(allowed_extensions)
                )
        
        return avatar
    
    def clean_website(self):
        """Валидация веб-сайта"""
        website = self.cleaned_data.get('website')
        
        if website and not website.startswith(('http://', 'https://')):
            website = 'https://' + website
        
        return website
    
    def clean_twitter(self):
        """Валидация Twitter"""
        twitter = self.cleaned_data.get('twitter')
        
        if twitter and not twitter.startswith(('http://', 'https://')):
            twitter = 'https://' + twitter
        
        return twitter
    
    def clean_instagram(self):
        """Валидация Instagram"""
        instagram = self.cleaned_data.get('instagram')
        
        if instagram and not instagram.startswith(('http://', 'https://')):
            instagram = 'https://' + instagram
        
        return instagram
    
    def clean_facebook(self):
        """Валидация Facebook"""
        facebook = self.cleaned_data.get('facebook')
        
        if facebook and not facebook.startswith(('http://', 'https://')):
            facebook = 'https://' + facebook
        
        return facebook


class PlaylistForm(forms.ModelForm):
    """Форма для создания/редактирования плейлиста"""
    
    class Meta:
        model = Playlist
        fields = ['name', 'description', 'is_public', 'is_featured']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название плейлиста'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Описание плейлиста'
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'is_featured': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
    
    def clean_name(self):
        """Валидация названия плейлиста"""
        name = self.cleaned_data.get('name')
        
        if name:
            name = name.strip()
            if len(name) < 2:
                raise forms.ValidationError('Название плейлиста должно содержать минимум 2 символа')
            
            if len(name) > 200:
                raise forms.ValidationError('Название плейлиста не должно превышать 200 символов')
        
        return name
    
    def clean_description(self):
        """Валидация описания плейлиста"""
        description = self.cleaned_data.get('description')
        
        if description:
            description = description.strip()
            if len(description) > 1000:
                raise forms.ValidationError('Описание плейлиста не должно превышать 1000 символов')
        
        return description


class UserSearchForm(forms.Form):
    """Форма поиска пользователей"""
    q = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск пользователей...',
            'aria-label': 'Search users'
        })
    )
    
    sort_by = forms.ChoiceField(
        choices=[
            ('relevance', 'По релевантности'),
            ('subscribers', 'По подписчикам'),
            ('videos', 'По количеству видео'),
            ('date', 'По дате регистрации'),
        ],
        required=False,
        initial='relevance',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )


class NotificationSettingsForm(forms.Form):
    """Форма настроек уведомлений"""
    email_notifications = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Email уведомления'
    )
    
    new_video_notifications = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Новые видео от подписок'
    )
    
    comment_notifications = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Комментарии к видео'
    )
    
    like_notifications = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Лайки на видео'
    )
    
    subscriber_notifications = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Новые подписчики'
    )


class PrivacySettingsForm(forms.Form):
    """Форма настроек приватности"""
    is_public = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Публичный профиль'
    )
    
    show_subscribers = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Показывать подписчиков'
    )
    
    allow_comments = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Разрешить комментарии'
    )
    
    show_watch_history = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Показывать историю просмотров'
    )
    
    show_liked_videos = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Показывать любимые видео'
    )
