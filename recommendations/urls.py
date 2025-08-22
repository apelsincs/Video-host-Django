from django.urls import path
from . import views

app_name = 'recommendations'

urlpatterns = [
    # Рекомендации
    path('', views.recommendations_view, name='recommendations'),
    path('api/recommendations/', views.get_recommendations_api, name='recommendations_api'),
    
    # Настройки предпочтений
    path('preferences/', views.preferences_view, name='preferences'),
    path('preferences/update/', views.update_preferences, name='update_preferences'),
    
    # Аналитика
    path('analytics/', views.analytics_view, name='analytics'),
    path('api/analytics/', views.get_analytics_api, name='analytics_api'),
]
