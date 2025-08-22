// ===== ОСНОВНЫЕ ПЕРЕМЕННЫЕ И НАСТРОЙКИ =====
const CONFIG = {
    animations: {
        duration: 300,
        easing: 'cubic-bezier(0.4, 0, 0.2, 1)',
        stagger: 100
    },
    breakpoints: {
        mobile: 768,
        tablet: 992,
        desktop: 1200
    }
};

// ===== УТИЛИТЫ =====
const Utils = {
    // Проверка поддержки современных функций
    supports: {
        intersectionObserver: 'IntersectionObserver' in window,
        webAnimations: 'animate' in Element.prototype,
        customProperties: CSS.supports('--custom-property', 'value')
    },

    // Debounce функция
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    // Throttle функция
    throttle(func, limit) {
        let inThrottle;
        return function() {
            const args = arguments;
            const context = this;
            if (!inThrottle) {
                func.apply(context, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    },

    // Форматирование чисел
    formatNumber(num) {
        if (num >= 1000000) {
            return (num / 1000000).toFixed(1) + 'M';
        } else if (num >= 1000) {
            return (num / 1000).toFixed(1) + 'K';
        }
        return num.toString();
    },

    // Форматирование времени
    formatDuration(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;

        if (hours > 0) {
            return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
        }
        return `${minutes}:${secs.toString().padStart(2, '0')}`;
    },

    // Проверка видимости элемента
    isElementInViewport(el) {
        const rect = el.getBoundingClientRect();
        return (
            rect.top >= 0 &&
            rect.left >= 0 &&
            rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
            rect.right <= (window.innerWidth || document.documentElement.clientWidth)
        );
    },

    // Плавная прокрутка к элементу
    scrollToElement(element, offset = 0) {
        const elementPosition = element.getBoundingClientRect().top;
        const offsetPosition = elementPosition + window.pageYOffset - offset;

        window.scrollTo({
            top: offsetPosition,
            behavior: 'smooth'
        });
    }
};

// ===== АНИМАЦИИ =====
class AnimationManager {
    constructor() {
        this.observers = new Map();
        this.init();
    }

    init() {
        if (Utils.supports.intersectionObserver) {
            this.setupIntersectionObserver();
        } else {
            this.setupFallbackAnimations();
        }
    }

    setupIntersectionObserver() {
        const options = {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        };

        this.observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    this.animateElement(entry.target);
                    this.observer.unobserve(entry.target);
                }
            });
        }, options);

        // Наблюдаем за всеми элементами с классом animate-on-scroll
        document.querySelectorAll('.animate-on-scroll').forEach(el => {
            this.observer.observe(el);
        });
    }

    setupFallbackAnimations() {
        // Fallback для браузеров без поддержки IntersectionObserver
        document.querySelectorAll('.animate-on-scroll').forEach(el => {
            this.animateElement(el);
        });
    }

    animateElement(element) {
        const animationType = element.dataset.animation || 'fadeInUp';
        const delay = parseInt(element.dataset.delay) || 0;

        setTimeout(() => {
            element.classList.add(`animate-${animationType}`);
            element.classList.add('animated');
        }, delay);
    }

    // Анимация появления элементов с задержкой
    staggerAnimation(elements, animationClass, staggerDelay = 100) {
        elements.forEach((element, index) => {
            setTimeout(() => {
                element.classList.add(animationClass);
            }, index * staggerDelay);
        });
    }

    // Анимация счетчика
    animateCounter(element, target, duration = 2000) {
        const start = 0;
        const increment = target / (duration / 16);
        let current = start;

        const timer = setInterval(() => {
            current += increment;
            if (current >= target) {
                current = target;
                clearInterval(timer);
            }
            element.textContent = Utils.formatNumber(Math.floor(current));
        }, 16);
    }
}

// ===== БОКОВАЯ ПАНЕЛЬ =====
class SidebarManager {
    constructor() {
        this.sidebar = document.querySelector('.sidebar');
        this.toggleBtn = document.querySelector('.sidebar-toggle');
        this.overlay = document.querySelector('.sidebar-overlay');
        this.isOpen = false;
        
        this.init();
    }

    init() {
        if (this.toggleBtn) {
            this.toggleBtn.addEventListener('click', () => this.toggle());
        }

        if (this.overlay) {
            this.overlay.addEventListener('click', () => this.close());
        }

        // Закрытие по Escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.isOpen) {
                this.close();
            }
        });

        // Адаптивное поведение
        this.handleResize();
        window.addEventListener('resize', Utils.debounce(() => this.handleResize(), 250));
    }

    toggle() {
        if (this.isOpen) {
            this.close();
        } else {
            this.open();
        }
    }

    open() {
        this.sidebar.classList.add('show');
        this.overlay?.classList.add('show');
        this.isOpen = true;
        document.body.style.overflow = 'hidden';
        
        // Анимация появления
        this.sidebar.style.transform = 'translateX(0)';
    }

    close() {
        this.sidebar.classList.remove('show');
        this.overlay?.classList.remove('show');
        this.isOpen = false;
        document.body.style.overflow = '';
        
        // Анимация скрытия
        this.sidebar.style.transform = 'translateX(-100%)';
    }

    handleResize() {
        if (window.innerWidth <= CONFIG.breakpoints.tablet) {
            this.sidebar.style.position = 'fixed';
            this.sidebar.style.transform = 'translateX(-100%)';
        } else {
            this.sidebar.style.position = 'fixed';
            this.sidebar.style.transform = 'translateX(0)';
        }
    }
}

// ===== ПОИСК =====
class SearchManager {
    constructor() {
        this.searchInput = document.querySelector('.search-input');
        this.searchResults = document.querySelector('.search-results');
        this.searchForm = document.querySelector('.search-form');
        
        this.init();
    }

    init() {
        if (this.searchInput) {
            this.setupSearchInput();
        }

        if (this.searchForm) {
            this.setupSearchForm();
        }
    }

    setupSearchInput() {
        // Живой поиск с debounce
        this.searchInput.addEventListener('input', Utils.debounce((e) => {
            const query = e.target.value.trim();
            if (query.length >= 2) {
                this.performLiveSearch(query);
            } else {
                this.clearResults();
            }
        }, 300));

        // Фокус и blur
        this.searchInput.addEventListener('focus', () => {
            this.searchInput.parentElement.classList.add('focused');
        });

        this.searchInput.addEventListener('blur', () => {
            this.searchInput.parentElement.classList.remove('focused');
        });
    }

    setupSearchForm() {
        this.searchForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const query = this.searchInput.value.trim();
            if (query) {
                this.submitSearch(query);
            }
        });
    }

    async performLiveSearch(query) {
        try {
            const response = await fetch(`/api/search/suggestions/?q=${encodeURIComponent(query)}`);
            const data = await response.json();
            this.displaySuggestions(data.suggestions || []);
        } catch (error) {
            console.error('Ошибка живого поиска:', error);
        }
    }

    displaySuggestions(suggestions) {
        if (!this.searchResults) return;

        if (suggestions.length === 0) {
            this.searchResults.innerHTML = '<div class="no-results">Ничего не найдено</div>';
            return;
        }

        const html = suggestions.map(suggestion => `
            <div class="search-suggestion" data-query="${suggestion.query}">
                <i class="fas fa-search"></i>
                <span>${suggestion.query}</span>
            </div>
        `).join('');

        this.searchResults.innerHTML = html;
        this.searchResults.style.display = 'block';

        // Обработчики кликов по предложениям
        this.searchResults.querySelectorAll('.search-suggestion').forEach(el => {
            el.addEventListener('click', () => {
                this.searchInput.value = el.dataset.query;
                this.submitSearch(el.dataset.query);
            });
        });
    }

    clearResults() {
        if (this.searchResults) {
            this.searchResults.style.display = 'none';
        }
    }

    submitSearch(query) {
        // Перенаправление на страницу поиска
        window.location.href = `/search/?q=${encodeURIComponent(query)}`;
    }
}

// ===== ВИДЕО ПЛЕЙЕР =====
class VideoPlayer {
    constructor(videoElement) {
        this.video = videoElement;
        this.controls = this.createControls();
        this.isPlaying = false;
        this.currentTime = 0;
        this.duration = 0;
        
        this.init();
    }

    createControls() {
        const controls = document.createElement('div');
        controls.className = 'video-controls';
        controls.innerHTML = `
            <div class="progress-bar">
                <div class="progress-fill"></div>
            </div>
            <div class="controls-main">
                <button class="play-pause-btn">
                    <i class="fas fa-play"></i>
                </button>
                <div class="time-display">
                    <span class="current-time">0:00</span>
                    <span>/</span>
                    <span class="duration">0:00</span>
                </div>
                <div class="controls-right">
                    <button class="volume-btn">
                        <i class="fas fa-volume-up"></i>
                    </button>
                    <button class="fullscreen-btn">
                        <i class="fas fa-expand"></i>
                    </button>
                </div>
            </div>
        `;

        this.video.parentElement.appendChild(controls);
        return controls;
    }

    init() {
        this.setupEventListeners();
        this.updateTimeDisplay();
    }

    setupEventListeners() {
        // Кнопка play/pause
        const playPauseBtn = this.controls.querySelector('.play-pause-btn');
        playPauseBtn.addEventListener('click', () => this.togglePlay());

        // Прогресс бар
        const progressBar = this.controls.querySelector('.progress-bar');
        progressBar.addEventListener('click', (e) => this.seek(e));

        // Обновление времени
        this.video.addEventListener('timeupdate', () => this.updateProgress());
        this.video.addEventListener('loadedmetadata', () => this.updateDuration());

        // Громкость
        const volumeBtn = this.controls.querySelector('.volume-btn');
        volumeBtn.addEventListener('click', () => this.toggleMute());

        // Полноэкранный режим
        const fullscreenBtn = this.controls.querySelector('.fullscreen-btn');
        fullscreenBtn.addEventListener('click', () => this.toggleFullscreen());

        // Скрытие контролов
        let controlsTimeout;
        this.video.addEventListener('mousemove', () => {
            this.showControls();
            clearTimeout(controlsTimeout);
            controlsTimeout = setTimeout(() => this.hideControls(), 3000);
        });
    }

    togglePlay() {
        if (this.isPlaying) {
            this.pause();
        } else {
            this.play();
        }
    }

    play() {
        this.video.play();
        this.isPlaying = true;
        this.updatePlayButton();
    }

    pause() {
        this.video.pause();
        this.isPlaying = false;
        this.updatePlayButton();
    }

    updatePlayButton() {
        const icon = this.controls.querySelector('.play-pause-btn i');
        icon.className = this.isPlaying ? 'fas fa-pause' : 'fas fa-play';
    }

    seek(e) {
        const rect = e.currentTarget.getBoundingClientRect();
        const percent = (e.clientX - rect.left) / rect.width;
        this.video.currentTime = percent * this.video.duration;
    }

    updateProgress() {
        const progressFill = this.controls.querySelector('.progress-fill');
        const percent = (this.video.currentTime / this.video.duration) * 100;
        progressFill.style.width = percent + '%';
        
        this.currentTime = this.video.currentTime;
        this.updateTimeDisplay();
    }

    updateDuration() {
        this.duration = this.video.duration;
        this.updateTimeDisplay();
    }

    updateTimeDisplay() {
        const currentTimeEl = this.controls.querySelector('.current-time');
        const durationEl = this.controls.querySelector('.duration');
        
        currentTimeEl.textContent = Utils.formatDuration(this.currentTime);
        durationEl.textContent = Utils.formatDuration(this.duration);
    }

    toggleMute() {
        this.video.muted = !this.video.muted;
        const icon = this.controls.querySelector('.volume-btn i');
        icon.className = this.video.muted ? 'fas fa-volume-mute' : 'fas fa-volume-up';
    }

    toggleFullscreen() {
        if (!document.fullscreenElement) {
            this.video.requestFullscreen();
        } else {
            document.exitFullscreen();
        }
    }

    showControls() {
        this.controls.style.opacity = '1';
    }

    hideControls() {
        this.controls.style.opacity = '0';
    }
}

// ===== УВЕДОМЛЕНИЯ =====
class NotificationManager {
    constructor() {
        this.container = this.createContainer();
        this.notifications = [];
        this.init();
    }

    createContainer() {
        const container = document.createElement('div');
        container.className = 'notification-container';
        document.body.appendChild(container);
        return container;
    }

    init() {
        // Автоматическое удаление уведомлений
        setInterval(() => {
            this.cleanup();
        }, 1000);
    }

    show(message, type = 'info', duration = 5000) {
        const notification = this.createNotification(message, type);
        this.notifications.push(notification);
        
        // Анимация появления
        notification.style.transform = 'translateX(100%)';
        notification.style.opacity = '0';
        
        setTimeout(() => {
            notification.style.transform = 'translateX(0)';
            notification.style.opacity = '1';
        }, 10);

        // Автоматическое скрытие
        if (duration > 0) {
            setTimeout(() => {
                this.hide(notification);
            }, duration);
        }

        return notification;
    }

    createNotification(message, type) {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <i class="fas fa-${this.getIcon(type)}"></i>
                <span>${message}</span>
            </div>
            <button class="notification-close">
                <i class="fas fa-times"></i>
            </button>
        `;

        // Обработчик закрытия
        notification.querySelector('.notification-close').addEventListener('click', () => {
            this.hide(notification);
        });

        this.container.appendChild(notification);
        return notification;
    }

    getIcon(type) {
        const icons = {
            success: 'check-circle',
            error: 'exclamation-circle',
            warning: 'exclamation-triangle',
            info: 'info-circle'
        };
        return icons[type] || 'info-circle';
    }

    hide(notification) {
        notification.style.transform = 'translateX(100%)';
        notification.style.opacity = '0';
        
        setTimeout(() => {
            if (notification.parentElement) {
                notification.parentElement.removeChild(notification);
            }
            this.notifications = this.notifications.filter(n => n !== notification);
        }, 300);
    }

    cleanup() {
        this.notifications = this.notifications.filter(notification => {
            if (!notification.parentElement) {
                return false;
            }
            return true;
        });
    }

    // Успешное уведомление
    success(message, duration) {
        return this.show(message, 'success', duration);
    }

    // Ошибка
    error(message, duration) {
        return this.show(message, 'error', duration);
    }

    // Предупреждение
    warning(message, duration) {
        return this.show(message, 'warning', duration);
    }

    // Информация
    info(message, duration) {
        return this.show(message, 'info', duration);
    }
}

// ===== ФОРМЫ =====
class FormManager {
    constructor() {
        this.forms = document.querySelectorAll('form');
        this.init();
    }

    init() {
        this.forms.forEach(form => {
            this.setupForm(form);
        });
    }

    setupForm(form) {
        // Валидация в реальном времени
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            input.addEventListener('blur', () => this.validateField(input));
            input.addEventListener('input', () => this.clearFieldError(input));
        });

        // Отправка формы
        form.addEventListener('submit', (e) => this.handleSubmit(e, form));
    }

    validateField(field) {
        const value = field.value.trim();
        let isValid = true;
        let errorMessage = '';

        // Проверка обязательных полей
        if (field.hasAttribute('required') && !value) {
            isValid = false;
            errorMessage = 'Это поле обязательно для заполнения';
        }

        // Проверка email
        if (field.type === 'email' && value) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(value)) {
                isValid = false;
                errorMessage = 'Введите корректный email адрес';
            }
        }

        // Проверка минимальной длины
        if (field.hasAttribute('minlength')) {
            const minLength = parseInt(field.getAttribute('minlength'));
            if (value.length < minLength) {
                isValid = false;
                errorMessage = `Минимальная длина: ${minLength} символов`;
            }
        }

        if (!isValid) {
            this.showFieldError(field, errorMessage);
        }

        return isValid;
    }

    showFieldError(field, message) {
        this.clearFieldError(field);
        
        const errorDiv = document.createElement('div');
        errorDiv.className = 'field-error';
        errorDiv.textContent = message;
        
        field.parentElement.appendChild(errorDiv);
        field.classList.add('is-invalid');
    }

    clearFieldError(field) {
        const errorDiv = field.parentElement.querySelector('.field-error');
        if (errorDiv) {
            errorDiv.remove();
        }
        field.classList.remove('is-invalid');
    }

    async handleSubmit(e, form) {
        e.preventDefault();
        
        // Валидация всех полей
        const inputs = form.querySelectorAll('input, textarea, select');
        let isValid = true;
        
        inputs.forEach(input => {
            if (!this.validateField(input)) {
                isValid = false;
            }
        });

        if (!isValid) {
            return false;
        }

        // Показ индикатора загрузки
        const submitBtn = form.querySelector('button[type="submit"]');
        const originalText = submitBtn.textContent;
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Отправка...';

        try {
            // Здесь можно добавить AJAX отправку
            // await this.submitForm(form);
            
            // Успешная отправка
            notificationManager.success('Форма успешно отправлена!');
            form.reset();
            
        } catch (error) {
            notificationManager.error('Ошибка при отправке формы');
        } finally {
            // Восстановление кнопки
            submitBtn.disabled = false;
            submitBtn.textContent = originalText;
        }
    }
}

// ===== ЗАГРУЗКА ФАЙЛОВ =====
class FileUploadManager {
    constructor() {
        this.dropZones = document.querySelectorAll('.file-drop-zone');
        this.init();
    }

    init() {
        this.dropZones.forEach(zone => {
            this.setupDropZone(zone);
        });
    }

    setupDropZone(zone) {
        const input = zone.querySelector('input[type="file"]');
        const preview = zone.querySelector('.file-preview');
        const text = zone.querySelector('.drop-zone-text');

        // Drag and Drop события
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('dragover');
        });

        zone.addEventListener('dragleave', () => {
            zone.classList.remove('dragover');
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('dragover');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.handleFiles(files, input, preview, text);
            }
        });

        // Клик по зоне
        zone.addEventListener('click', () => {
            input.click();
        });

        // Изменение input
        input.addEventListener('change', (e) => {
            const files = e.target.files;
            if (files.length > 0) {
                this.handleFiles(files, input, preview, text);
            }
        });
    }

    handleFiles(files, input, preview, text) {
        const file = files[0];
        
        // Проверка типа файла
        if (!this.isValidFileType(file)) {
            notificationManager.error('Неподдерживаемый тип файла');
            return;
        }

        // Проверка размера
        if (!this.isValidFileSize(file)) {
            notificationManager.error('Файл слишком большой');
            return;
        }

        // Превью
        this.showPreview(file, preview, text);
        
        // Обновление input
        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(file);
        input.files = dataTransfer.files;
    }

    isValidFileType(file) {
        const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'video/mp4', 'video/webm'];
        return allowedTypes.includes(file.type);
    }

    isValidFileSize(file) {
        const maxSize = 100 * 1024 * 1024; // 100MB
        return file.size <= maxSize;
    }

    showPreview(file, preview, text) {
        if (file.type.startsWith('image/')) {
            const reader = new FileReader();
            reader.onload = (e) => {
                preview.innerHTML = `<img src="${e.target.result}" alt="Preview">`;
                text.style.display = 'none';
            };
            reader.readAsDataURL(file);
        } else if (file.type.startsWith('video/')) {
            preview.innerHTML = `
                <div class="video-preview">
                    <i class="fas fa-video"></i>
                    <span>${file.name}</span>
                </div>
            `;
            text.style.display = 'none';
        }
    }
}

// ===== ИНИЦИАЛИЗАЦИЯ =====
document.addEventListener('DOMContentLoaded', () => {
    // Инициализация менеджеров
    window.animationManager = new AnimationManager();
    window.sidebarManager = new SidebarManager();
    window.searchManager = new SearchManager();
    window.notificationManager = new NotificationManager();
    window.formManager = new FormManager();
    window.fileUploadManager = new FileUploadManager();

    // Инициализация видео плееров
    document.querySelectorAll('video').forEach(video => {
        new VideoPlayer(video);
    });

    // Анимация появления элементов при загрузке
    const animatedElements = document.querySelectorAll('.animate-on-load');
    if (animatedElements.length > 0) {
        animationManager.staggerAnimation(animatedElements, 'animate-fade-in-up');
    }

    // Обработка ошибок
    window.addEventListener('error', (e) => {
        console.error('JavaScript ошибка:', e.error);
        notificationManager.error('Произошла ошибка на странице');
    });

    // Обработка необработанных промисов
    window.addEventListener('unhandledrejection', (e) => {
        console.error('Необработанный промис:', e.reason);
        notificationManager.error('Произошла ошибка при выполнении операции');
    });

    console.log('YouTube Clone - JavaScript инициализирован');
});

// ===== ГЛОБАЛЬНЫЕ ФУНКЦИИ =====
window.YouTubeClone = {
    // Показать уведомление
    notify: (message, type, duration) => {
        return notificationManager.show(message, type, duration);
    },

    // Анимация элемента
    animate: (element, animationClass) => {
        element.classList.add(animationClass);
    },

    // Плавная прокрутка
    scrollTo: (element, offset) => {
        Utils.scrollToElement(element, offset);
    },

    // Форматирование чисел
    formatNumber: (num) => {
        return Utils.formatNumber(num);
    },

    // Форматирование времени
    formatDuration: (seconds) => {
        return Utils.formatDuration(seconds);
    }
};
