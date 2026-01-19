# Foodgram

## Описание проекта

Поект «Фудграм» — сайт, на котором пользователи будут публиковать свои рецепты, добавлять чужие рецепты в избранное и подписываться на публикации других авторов. Зарегистрированным пользователям также будет доступен сервис «Список покупок». Он позволит создавать список продуктов, которые нужно купить для приготовления выбранных блюд.

## Автор

**ФИО**: Агапов Арсений Михайлович  
**Контакт**: [GitHub](https://github.com/Promf) | [Email](arsenyover@gmail.com)

## Техно-стек

**Язык**: Python 3.10.11  
**Фреймворк**: Django 5.2.1, Django REST Framework, Djoser, django-filter  
**База данных**: PostgreSQL 14.0  
**Контейнеризация**: Docker, Docker Compose
**Сервер**: Gunicorn + Nginx(для продакшена)
**Прочее**: drf-extra-fields (Base64ImageField), Git

## Запуск проекта

Нужно клонировать репозиторий и перейти в него (директорию) в команддной строке:

```bash
git clone https://github.com/Promf/foodgram-st.git 
```

```bash
cd foodgram-st
```

Необходимо запустить docker compose, находясь в нужных директориях:

```bash
cd infra
```
В директории `infra` необходимо создать файл `.env`, написать в нем следующее:

```
POSTGRES_USER=django
POSTGRES_PASSWORD=<your_password>
POSTGRES_DB=django
DB_HOST=db
DB_PORT=5432
DJANGO_SECRET_KEY=<your_unique_secret_key>
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
DEBUG=False
```

```bash
docker compose up --build
```

Далее нужно выполнить миграции внутри БД:

```bash
docker compose exec backend python manage.py migrate
```

Следующим шагом нужно загрузить статику:

```bash
docker compose exec backend python manage.py collectstatic
```

И последний шаг – загрузить ингредиенты в БД :

```bash
docker compose exec backend python manage.py load_ingredients
```
Альтернатива (если у вас именно Django-фикстура в формате loaddata):

```bash
docker compose exec backend python manage.py loaddata data/ingredients.json
```

(Опционально) создайте суперпользователя:

```bash
docker compose exec backend python manage.py createsuperuser
```

### Доступ к страницам по ссылкам:
- [Главная страница:](http://localhost:8000/)

- [Админ-панель:](http://localhost:8000/admin/)

- [Документация API:](http://localhost:8000/api/docs/)
