from django import forms
from django.contrib.auth.models import User
from .models import Video, Comment, Category


class VideoUploadForm(forms.ModelForm):
    """Форма для загрузки видео"""
    
    class Meta:
        model = Video
        fields = ['title', 'description', 'video_file', 'thumbnail', 'category', 'is_public']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название видео'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Опишите ваше видео'
            }),
            'video_file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'video/*'
            }),
            'thumbnail': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Устанавливаем пустую опцию для категории
        self.fields['category'].empty_label = "Выберите категорию"
        
        # Добавляем валидацию размера файла
        self.fields['video_file'].widget.attrs['max_size'] = 500 * 1024 * 1024  # 500MB
        self.fields['thumbnail'].widget.attrs['max_size'] = 10 * 1024 * 1024  # 10MB
    
    def clean_video_file(self):
        """Валидация видео файла"""
        video_file = self.cleaned_data.get('video_file')
        
        if video_file:
            # Проверяем размер файла (500MB)
            if video_file.size > 500 * 1024 * 1024:
                raise forms.ValidationError('Размер видео файла не должен превышать 500MB')
            
            # Проверяем расширение файла
            allowed_extensions = ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm', '.mkv']
            file_extension = video_file.name.lower()
            
            if not any(file_extension.endswith(ext) for ext in allowed_extensions):
                raise forms.ValidationError(
                    'Поддерживаются только следующие форматы: ' + 
                    ', '.join(allowed_extensions)
                )
        
        return video_file
    
    def clean_thumbnail(self):
        """Валидация превью"""
        thumbnail = self.cleaned_data.get('thumbnail')
        
        if thumbnail:
            # Проверяем размер файла (10MB)
            if thumbnail.size > 10 * 1024 * 1024:
                raise forms.ValidationError('Размер изображения не должен превышать 10MB')
            
            # Проверяем расширение файла
            allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp']
            file_extension = thumbnail.name.lower()
            
            if not any(file_extension.endswith(ext) for ext in allowed_extensions):
                raise forms.ValidationError(
                    'Поддерживаются только следующие форматы изображений: ' + 
                    ', '.join(allowed_extensions)
                )
        
        return thumbnail


class CommentForm(forms.ModelForm):
    """Форма для комментариев"""
    
    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Добавьте комментарий...',
                'maxlength': 1000
            }),
        }
    
    def clean_content(self):
        """Валидация содержимого комментария"""
        content = self.cleaned_data.get('content')
        
        if content:
            # Проверяем длину
            if len(content.strip()) < 2:
                raise forms.ValidationError('Комментарий должен содержать минимум 2 символа')
            
            if len(content) > 1000:
                raise forms.ValidationError('Комментарий не должен превышать 1000 символов')
        
        return content.strip()


class VideoSearchForm(forms.Form):
    """Форма поиска видео"""
    q = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск видео...',
            'aria-label': 'Search'
        })
    )
    
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="Все категории",
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    sort_by = forms.ChoiceField(
        choices=[
            ('relevance', 'По релевантности'),
            ('date', 'По дате'),
            ('views', 'По просмотрам'),
            ('likes', 'По лайкам'),
        ],
        required=False,
        initial='relevance',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    duration = forms.ChoiceField(
        choices=[
            ('any', 'Любая длительность'),
            ('short', 'Короткие (менее 4 минут)'),
            ('medium', 'Средние (4-20 минут)'),
            ('long', 'Длинные (более 20 минут)'),
        ],
        required=False,
        initial='any',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )


class VideoFilterForm(forms.Form):
    """Форма фильтрации видео"""
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="Все категории",
        widget=forms.Select(attrs={
            'class': 'form-control',
            'onchange': 'this.form.submit()'
        })
    )
    
    sort_by = forms.ChoiceField(
        choices=[
            ('latest', 'Сначала новые'),
            ('oldest', 'Сначала старые'),
            ('views', 'По просмотрам'),
            ('likes', 'По лайкам'),
            ('comments', 'По комментариям'),
        ],
        required=False,
        initial='latest',
        widget=forms.Select(attrs={
            'class': 'form-control',
            'onchange': 'this.form.submit()'
        })
    )
    
    duration = forms.ChoiceField(
        choices=[
            ('any', 'Любая длительность'),
            ('short', 'Короткие'),
            ('medium', 'Средние'),
            ('long', 'Длинные'),
        ],
        required=False,
        initial='any',
        widget=forms.Select(attrs={
            'class': 'form-control',
            'onchange': 'this.form.submit()'
        })
    )


class CategoryForm(forms.ModelForm):
    """Форма для создания/редактирования категории"""
    
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название категории'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Описание категории'
            }),
        }
    
    def clean_name(self):
        """Валидация названия категории"""
        name = self.cleaned_data.get('name')
        
        if name:
            # Проверяем уникальность
            if Category.objects.filter(name__iexact=name).exists():
                raise forms.ValidationError('Категория с таким названием уже существует')
        
        return name.strip()
