# MVP_HSE

**Gifty AI** помогает подобрать персональный подарок даже человеку, которого вы плохо знаете. Искусственный интеллект определяет возможные интересы получателя, учитывает бюджет и повод, оценивает уместность подарка и находит подходящие товары на российских маркетплейсах.

## Интерактивный прототип интерфейса

Для регистрации и входа запустите Flask из корня проекта с Python 3.11 или новее. Используйте отдельную базу для аккаунтов, чтобы не смешивать их с демонстрационной подборкой.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:APP_ENV = 'development'
$env:DATABASE_URL = 'sqlite:///gifty.sqlite3'
.\.venv\Scripts\python.exe -m flask --app gifty db upgrade
.\.venv\Scripts\python.exe -m flask --app gifty run --port 8002
```

[Открыть комнату Gifty AI](http://127.0.0.1:8002/#home). Без Flask доступен только гостевой просмотр. Демо-профили из старого прототипа не дают доступа к аккаунтам.

В комнате нажимайте на предметы или выбирайте разделы сверху. На телефоне листайте комнату по горизонтали. С клавиатуры выбирайте предметы через Tab и открывайте через Enter. Esc отменяет приближение или возвращает в комнату.

Аккаунты и сессии хранятся на сервере. Срок сессии составляет семь дней. История, демо-токены, корзина, избранное и вишлист остаются в браузере отдельно для каждого профиля. Каталог демонстрационный, чат подбирает идеи по ключевым словам. Подтверждение почты и восстановление пароля пока не реализованы.

## База данных MVP

Первый этап охватывает аккаунты, получателей и их интересы, ИИ-диалоги, запросы на подбор, каталог, рекомендации, избранное и продуктовую аналитику.

Локальный запуск в PowerShell с Python 3.11 или новее

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:APP_ENV = 'development'
$env:DATABASE_URL = 'sqlite:///gifty.sqlite3'
.\.venv\Scripts\python.exe -m flask --app gifty db upgrade
.\.venv\Scripts\python.exe -m pytest -q
```

[Документация базы данных](docs/database/README.md) описывает демонстрационную базу, PostgreSQL, миграции, SQL-отчёты и следующие этапы.

## Посмотреть демо-подборку

После установки зависимостей выполните из корня проекта в PowerShell.

```powershell
$env:APP_ENV = 'development'
$env:DATABASE_URL = 'sqlite:///gifty_demo.sqlite3'
.\.venv\Scripts\python.exe -m flask --app gifty db upgrade
.\.venv\Scripts\python.exe -m flask --app gifty seed-demo
.\.venv\Scripts\python.exe -m flask --app gifty run
```

Откройте [локальную страницу](http://127.0.0.1:5000/preview/). Она показывает идею, снимок параметров подбора и предложения из демонстрационной базы. Для другой базы на странице /preview/ доступны команды подготовки демо.
