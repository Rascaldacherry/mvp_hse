# MVP_HSE

**Gifty AI** помогает подобрать персональный подарок даже человеку, которого вы плохо знаете. Искусственный интеллект определяет возможные интересы получателя, учитывает бюджет и повод, оценивает уместность подарка и находит подходящие товары на российских маркетплейсах.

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

Откройте [локальную страницу](http://127.0.0.1:5000/). Она показывает идею, снимок параметров подбора и предложения из демонстрационной базы. Для другой базы на главной странице доступны команды подготовки демо.
