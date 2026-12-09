# Миграции базы данных

Модели находятся в `gifty/models/`. Импорт в `gifty/models/__init__.py` регистрирует их для Alembic. Начальная ревизия `0001` в `migrations/versions/` описывает схему независимо от ORM. Запуск Flask не создаёт таблицы. Для SQLite Flask-Migrate генерирует пакетные операции изменения таблиц, а для PostgreSQL обычные DDL-операции. [Документация Flask-Migrate](https://flask-migrate.readthedocs.io/en/latest/index.html)

## Рабочий процесс

1. Обновите свою ветку и примените существующие миграции.
2. Измените модели своего модуля и подключите новые классы в реестре. Создайте ревизию и проверьте сгенерированный SQL вручную, включая порядок ограничений, переименования и поведение с существующими строками.
3. Прогоните обновление, проверку схемы и тесты. Проверяйте downgrade в одноразовой базе. Обновите словарь, схему, диаграммы и отчёты, на которые влияет изменение.
4. При нескольких вершинах согласуйте объединение ревизий через `flask --app gifty db merge`. Опубликованные миграции меняйте новой ревизией. Для обязательного поля в таблице с данными сначала добавьте nullable-колонку, заполните её и затем добавьте ограничение.

```powershell
python -m flask --app gifty db upgrade
python -m flask --app gifty db current
python -m flask --app gifty db migrate -m "Describe schema change"
python -m flask --app gifty db upgrade
python -m flask --app gifty db check
python -m pytest -q
```

Для просмотра DDL используйте `python -m flask --app gifty db upgrade --sql` с нужным `DATABASE_URL`. `db downgrade base` удаляет таблицы MVP и их данные. Для пакетных миграций SQLite с входящими внешними ключами отдельно проверьте необходимость временного изменения `PRAGMA foreign_keys` до начала транзакции, восстановите настройку и проверьте `PRAGMA foreign_key_check`. [Рекомендации Alembic по пакетным миграциям](https://alembic.sqlalchemy.org/en/latest/batch.html)

## Тестирование PostgreSQL

Задайте `TEST_POSTGRES_URL` для отдельной тестовой базы с правом `CREATE SCHEMA`. Тесты запускают одни и те же сценарии на SQLite и PostgreSQL. Для каждого теста создаётся случайная схема и удаляется после прогона. Команда `seed-demo` проверяется на отдельной SQLite-базе.

```powershell
$env:TEST_POSTGRES_URL = 'postgresql+psycopg://test_user:password@localhost:5432/gifty_test'
python -m pytest -q
```

## Резервное копирование

Перед выпуском отработайте восстановление. Для активной SQLite-базы используйте SQLite Backup API или команду `.backup`. Для PostgreSQL сохраняйте дамп `pg_dump -Fc` и проверяйте `pg_restore` в пустую базу. Ограничьте доступ к дампам и задайте сроки хранения. Для подключения `pg_dump` передайте обычный PostgreSQL URI без суффикса `+psycopg` или используйте настройки `libpq`. При переносе SQLite → PostgreSQL сначала примените миграции к пустой базе, затем перенесите строки в порядке внешних ключей и синхронизируйте последовательности ID. Сверьте число строк и суммы по валютам перед переключением DSN. [SQLite Backup API](https://sqlite.org/backup.html) · [pg_dump](https://www.postgresql.org/docs/current/app-pgdump.html)
