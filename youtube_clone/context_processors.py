from videos.models import Category
from accounts.models import Notification


def common_context(request):
    """Добавляет общие данные в контекст всех шаблонов"""
    context = {}
    
    # Добавляем категории для боковой панели
    try:
        context['categories'] = Category.objects.all()[:10]
    except:
        context['categories'] = []
    
    # Добавляем количество непрочитанных уведомлений для авторизованных пользователей
    if request.user.is_authenticated:
        try:
            context['unread_notifications_count'] = Notification.objects.filter(
                recipient=request.user,
                is_read=False
            ).count()
        except:
            context['unread_notifications_count'] = 0
    else:
        context['unread_notifications_count'] = 0
    
    return context
