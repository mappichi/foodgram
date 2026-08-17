[![Main Foodgram Workflow](https://github.com/mappichi/foodgram/actions/workflows/main.yml/badge.svg?branch=main)](https://github.com/mappichi/foodgram/actions/workflows/main.yml)

[Адрес проекта](https://foodgram.viewdns.net)

# Описание проекта:

Foodgram – платформа для обмена рецептами. Для анонимных пользователей предоставлена возможность регистрации и авторизации на сайте, просмотр рецептов, опубликованных различными авторами. Авторизация даёт больше преимуществ: с ней можно добавлять понравившиеся рецепты в избранное и список покупок, из которого можно скачать список продуктов для приготовления блюда из рецепта в формате ".txt", подписываться на авторов, опубликовывать собственные рецепты, редактировать их и удалять, редактировать свой профиль. Редактирование и удаление чужого материала недоступно!

## Стек технологий:

– Python 3.12 ;
– Django 5.1 ;
– Django REST Framework 3.15 ;
– Djoser 3.2 ;
– Gunicorn 25.3 ;
– nginx ;
– React ;
– Docker

## Как запустить проект с помощью Docker:

Клонировать репозиторий и перейти в него в командной строке:

```
git clone https://github.com/mappichi/foodgram.git

cd foodgram
```

Создать файл .env с необходимыми переменными окружения:

– SECRET_KEY='your-secret-key'
– ALLOWED_HOSTS='localhost,127.0.0.1,ip вашего боевого сервера,доменное имя сайта
– CSRF_TRUSTED_ORIGINS=доменное имя сайта
– POSTGRES_USER=foodgram_user
– POSTGRES_PASSWORD=foodgram_password
– POSTGRES_DB=foodgram_db
– DB_HOST=db
– DB_PORT=5432

Выполнить миграции:

```
docker compose exec backend python manage.py migrate
```

Собрать статику:

```
docker compose exec backend python manage.py collectstatic
```

Загрузить фикстуры ингредиентов и тэгов:

```
docker compose exec backend python manage.py load_ingredients
```

```
docker compose exec backend python manage.py load_tags
```

При необходимости создать суперпользователя:

```
docker compose exec backend python manage.py createsuperuser
```

## Команды запуска:

После развёртывания docker контейнеры запускаются командой:

```
docker compose up -d
```

## Локальное развёртывание без участия Docker:

Необходимо установить на ваш локальный компьютер интерпретатор Python 3.12, а также СУБД PostgreSQL.


Клонировать репозиторий и перейти в него в командной строке:

```
git clone https://github.com/mappichi/foodgram.git
```

```
cd foodgram
```

Создать виртуальное окружение и активировать его (ОС – Windows):

```
python3 -m venv venv
```

```
source venv/Scripts/activate
```

Если OC Linux/macOS:

```
source venv/bin/activate
```

Установить зависимости:

```
pip install -r backend/requirements.txt
```

Создать файл .env с необходимыми переменными окружения:

– SECRET_KEY='your-secret-key'
– ALLOWED_HOSTS='localhost,127.0.0.1,ip.вашего.боевого.сервера,доменное-имя-сайта
– CSRF_TRUSTED_ORIGINS=доменное имя сайта
– POSTGRES_USER=foodgram_user
– POSTGRES_PASSWORD=foodgram_password
– POSTGRES_DB=foodgram_db
– DB_HOST=db
– DB_PORT=5432

Выполнить миграции:

```
python manage.py migrate
```

Загрузить фикстуры ингредиентов и тэгов:

```
python manage.py load_ingredients
```

```
python manage.py load_tags
```

При необходимости создать суперпользователя:

```
python manage.py createsuperuser
```

После запуска проект будет доступен по адресу: [Адрес проекта](http://127.0.0.1:8000/)

## Доступы:

[Главная страница](https://<доменное-имя-сайта>/)

[Админка](https://<доменное-имя-сайта>/admin/)

[API](https://<доменное-имя-сайта>/api/)

### Автор

Анна Балашкина. [Github](github.com/mappichi). [Почта](mappichi@yandex.ru)