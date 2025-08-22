#!/usr/bin/env python
"""
Скрипт для создания начальных данных для YouTube Clone
"""
import os
import sys
import django

# Настройка Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'youtube_clone.settings')
django.setup()

from django.contrib.auth.models import User
from videos.models import Category
from recommendations.models import UserPreference
from accounts.models import UserProfile


def create_categories():
    """Создает базовые категории"""
    categories_data = [
        {
            'name': 'Развлечения',
            'description': 'Юмористические видео, развлекательный контент',
            'slug': 'razvlecheniya'
        },
        {
            'name': 'Образование',
            'description': 'Обучающие видео, лекции, курсы',
            'slug': 'obrazovanie'
        },
        {
            'name': 'Музыка',
            'description': 'Музыкальные клипы, концерты, каверы',
            'slug': 'muzyka'
        },
        {
            'name': 'Игры',
            'description': 'Геймплей, обзоры игр, стримы',
            'slug': 'igry'
        },
        {
            'name': 'Новости',
            'description': 'Новостные репортажи, аналитика',
            'slug': 'novosti'
        },
        {
            'name': 'Спорт',
            'description': 'Спортивные события, тренировки, обзоры',
            'slug': 'sport'
        },
        {
            'name': 'Технологии',
            'description': 'Обзоры гаджетов, IT новости, программирование',
            'slug': 'tekhnologii'
        },
        {
            'name': 'Кулинария',
            'description': 'Рецепты, кулинарные мастер-классы',
            'slug': 'kulinariya'
        },
        {
            'name': 'Путешествия',
            'description': 'Влогги путешествий, обзоры мест',
            'slug': 'puteshestviya'
        },
        {
            'name': 'Красота и мода',
            'description': 'Макияж, стиль, модные тренды',
            'slug': 'krasota-i-moda'
        },
    ]
    
    created_categories = []
    for cat_data in categories_data:
        category, created = Category.objects.get_or_create(
            name=cat_data['name'],
            defaults={
                'description': cat_data['description'],
                'slug': cat_data.get('slug', '')
            }
        )
        if created:
            print(f"Создана категория: {category.name}")
        else:
            print(f"Категория уже существует: {category.name}")
        created_categories.append(category)
    
    return created_categories


def create_test_users():
    """Создает тестовых пользователей"""
    test_users_data = [
        {
            'username': 'testuser1',
            'email': 'test1@example.com',
            'password': 'testpass123',
            'first_name': 'Иван',
            'last_name': 'Петров'
        },
        {
            'username': 'testuser2',
            'email': 'test2@example.com',
            'password': 'testpass123',
            'first_name': 'Мария',
            'last_name': 'Сидорова'
        },
        {
            'username': 'testuser3',
            'email': 'test3@example.com',
            'password': 'testpass123',
            'first_name': 'Алексей',
            'last_name': 'Козлов'
        },
    ]
    
    created_users = []
    for user_data in test_users_data:
        user, created = User.objects.get_or_create(
            username=user_data['username'],
            defaults={
                'email': user_data['email'],
                'first_name': user_data['first_name'],
                'last_name': user_data['last_name'],
                'is_active': True
            }
        )
        
        if created:
            user.set_password(user_data['password'])
            user.save()
            print(f"Создан пользователь: {user.username}")
        else:
            print(f"Пользователь уже существует: {user.username}")
        
        created_users.append(user)
    
    return created_users


def create_user_preferences():
    """Создает предпочтения для пользователей"""
    users = User.objects.filter(is_active=True)
    
    for user in users:
        # Создаем профиль пользователя, если его нет
        profile, created = UserProfile.objects.get_or_create(user=user)
        if created:
            print(f"Создан профиль для пользователя: {user.username}")
        
        # Создаем предпочтения пользователя, если их нет
        preferences, created = UserPreference.objects.get_or_create(user=user)
        if created:
            print(f"Созданы предпочтения для пользователя: {user.username}")


def main():
    """Основная функция"""
    print("Создание начальных данных для YouTube Clone...")
    print("=" * 50)
    
    # Создаем категории
    print("\n1. Создание категорий...")
    categories = create_categories()
    
    # Создаем тестовых пользователей
    print("\n2. Создание тестовых пользователей...")
    users = create_test_users()
    
    # Создаем предпочтения пользователей
    print("\n3. Создание предпочтений пользователей...")
    create_user_preferences()
    
    print("\n" + "=" * 50)
    print("Начальные данные успешно созданы!")
    print(f"Создано категорий: {len(categories)}")
    print(f"Создано пользователей: {len(users)}")
    print("\nТестовые пользователи:")
    for user in users:
        print(f"  - {user.username} (пароль: testpass123)")


if __name__ == '__main__':
    main()
