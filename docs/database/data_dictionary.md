# Словарь данных

Типы соответствуют модели SQLAlchemy. `int` — INTEGER, `smallint` — SMALLINT, `bigint` — BIGINT, `str(n)` — VARCHAR(n), `bool` — BOOLEAN, `text` — TEXT, `date` — DATE, `json` — JSON. `utc` — DATETIME в SQLite и TIMESTAMP WITHOUT TIME ZONE в PostgreSQL, в обоих случаях UTC. ORM требует часовой пояс на входе и возвращает UTC. Для прямого SQL нормализуйте время до UTC перед записью. Все цены и бюджеты хранятся целыми числами в минимальных единицах валюты. Все поля с `?` допускают NULL. Указанные дефолты задаются в БД, кроме явно отмеченных ORM.

Во всех таблицах есть обязательный автоинкрементный `id int PK`. Для таблиц, у которых ниже указаны `created_at` и `updated_at`, первое поле заполняется при вставке через ORM, второе при вставке и обновлении. Оба типа `utc`, обязательны. Список составных ключей и индексов приведён в [схеме](schema.md). FK с правилом CASCADE удаляет зависимые строки, SET NULL очищает ссылку. Для остальных FK проверяется наличие целевой записи.

## `users`

| Поле | Тип | Значение и ограничения |
|---|---|---|fdghfdghetdfghtfhfth

| `email` | str(254) | Адрес, уникальный, непустой, в нижнем регистре и без пробелов по краям |
| `username` | str(80) | Логин с теми же правилами нормализации, уникальный |
| `password_hash` | str(255) | Хеш пароля Werkzeug, создаётся через `set_password` |
| `first_name`, `last_name` | str(100)? | Имя и фамилия |
| `avatar_url` | text? | URL фото |
| `role` | str(16) | `user` (дефолт), `seller`, `admin` |
| `is_active`, `email_verified` | bool | Активность и подтверждение адреса, дефолты True и False |
| `last_login_at` | utc? | Последний вход |
| `created_at`, `updated_at` | utc | Регистрация и обновление |

## `user_settings`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `user_id` | int | UNIQUE, FK `users.id` CASCADE |
| `language`, `timezone`, `currency` | str(16), str(64), str(3) | Язык интерфейса, IANA timezone и код валюты. Дефолты `ru`, `Europe/Moscow`, `RUB` |
| `city` | str(120)? | Город по умолчанию |
| `email_notifications`, `reminder_notifications`, `ai_personalization_enabled` | bool | Пользовательские настройки, дефолт False |
| `created_at`, `updated_at` | utc | Создание и изменение настроек |

## `recipients`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `user_id` | int | Владелец, FK `users.id` CASCADE |
| `name`, `avatar_url` | str(120), text? | Имя или псевдоним, URL изображения |
| `gender`, `birth_date`, `age_category` | str(30)?, date?, str(40)? | Гендер, день рождения, возрастная категория |
| `relationship_type`, `relationship_description` | str(40)?, text? | Тип отношений и контекст |
| `city` | str(120)? | Город получателя |
| `preferred_budget_min`, `preferred_budget_max` | bigint? | Границы бюджета в валюте настроек владельца, обе ≥ 0, минимум ≤ максимума |
| `description`, `notes` | text? | Описание, заметки |
| `created_at`, `updated_at` | utc | Создание и изменение профиля |

## `interests`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `name`, `category` | str(120), str(80) | Имя и категория. Пара уникальна |
| `description` | text? | Описание интереса |

## `recipient_interests`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `recipient_id`, `interest_id` | int | FK `recipients.id` CASCADE и `interests.id`. Пара уникальна |
| `weight`, `confidence` | smallint, smallint? | Вес и уверенность 0–100, дефолт веса 50 |
| `source_type` | str(16) | `manual` (дефолт), `text`, `social`, `image`, `feedback` |
| `source_description`, `is_confirmed` | text?, bool | Основание и подтверждение пользователем, дефолт False |
| `created_at`, `updated_at` | utc | Создание и изменение связи |

## `recipient_preferences`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `recipient_id` | int | FK `recipients.id` CASCADE |
| `preference_type`, `value` | str(40), str(255) | Тип и значение, уникальны вместе с `recipient_id` |
| `is_positive` | bool | Предпочтение или исключение, дефолт True |
| `created_at` | utc | Время добавления |

## `ai_conversations`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `user_id`, `guest_session_id` | int? | FK `users.id` и `user_sessions.id` CASCADE. Указан ровно один |
| `recipient_id` | int? | Составной FK `(recipient_id, user_id)` → `recipients(id, user_id)`. Допустим только для пользователя |
| `title`, `status` | str(200)?, str(16) | Заголовок, `active` (дефолт) или `archived` |
| `created_at`, `updated_at` | utc | Создание и изменение диалога |

## `ai_messages`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `conversation_id` | int | FK `ai_conversations.id` CASCADE |
| `role` | str(16) | `user`, `assistant`, `system` |
| `content`, `input_type` | text, str(16) | Сообщение и способ ввода `text` (дефолт), `voice`, `image`, `social_link` |
| `model_name` | str(100)? | Имя использованной модели |
| `created_at` | utc | Время сообщения |

## `gift_requests`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `user_id`, `guest_session_id` | int? | FK `users.id` и `user_sessions.id` CASCADE. Указан ровно один |
| `recipient_id` | int? | Составной FK `(recipient_id, user_id)` → `recipients(id, user_id)`. Допустим только для пользователя |
| `conversation_id` | int? | Составные FK к `ai_conversations` с проверкой пользователя или гостевой сессии |
| `occasion` | str(100)? | Повод |
| `budget_min`, `budget_max`, `currency` | bigint?, bigint?, str(3) | Границы ≥ 0 и минимум ≤ максимума, валюта по умолчанию RUB |
| `delivery_city`, `delivery_deadline` | str(120)?, date? | Город и желаемая дата доставки |
| `gift_style` | str(16) | `traditional`, `original`, `mixed` (дефолт) |
| `input_method` | str(16) | `quiz`, `text`, `voice`, `image`, `social` |
| `prompt`, `structured_requirements` | text?, json? | Исходный запрос, структурированные требования и снимок контекста |
| `status` | str(16) | `pending` (дефолт), `processing`, `completed`, `failed`, `canceled` |
| `created_at`, `completed_at` | utc, utc? | Создание и завершение |

## `gift_ideas`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `gift_request_id` | int | FK `gift_requests.id` CASCADE |
| `title`, `description` | str(255), text? | Название и описание идеи |
| `category_id` | int? | FK `product_categories.id` SET NULL |
| `recommendation_reason` | text? | Обоснование идеи |
| `estimated_price_min`, `estimated_price_max` | bigint? | Границы ≥ 0 и минимум ≤ максимума |
| `interest_score`, `context_score`, `budget_score`, `originality_score`, `overall_score` | smallint? | Баллы 0–100 |
| `rank_position` | int | Ранг > 0, уникален внутри подбора |
| `created_at` | utc | Время добавления |

## `marketplaces`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `name`, `website_url`, `logo_url` | str(120), text, text? | Уникальное название, сайт и логотип |
| `integration_type`, `is_active` | str(32), bool | Способ интеграции и активность, дефолты `manual` и True |
| `created_at` | utc | Время создания |

## `product_categories`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `parent_id` | int? | FK `product_categories.id` SET NULL, отличается от `id` |
| `name`, `description`, `slug` | str(120), text?, str(120) | Название, описание и уникальный URL-ключ |

## `products`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `category_id` | int? | FK `product_categories.id` SET NULL |
| `title`, `description` | str(255), text? | Название и описание товара |
| `brand`, `model`, `barcode` | str(120)?, str(120)?, str(32)? | Идентификация. Заполненный штрихкод уникален |
| `image_url`, `attributes` | text?, json? | URL изображения и характеристики товара |
| `created_at`, `updated_at` | utc | Жизненный цикл карточки |

## `product_offers`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `product_id`, `marketplace_id` | int | FK `products.id` и `marketplaces.id` |
| `external_product_id`, `external_offer_id` | str(150)? | Внешние ID. ID предложения уникален в пределах площадки при наличии |
| `product_url` | text | Ссылка на предложение |
| `price`, `original_price`, `currency` | bigint, bigint?, str(3) | Актуальная и исходная цены ≥ 0, дефолт RUB |
| `availability` | str(16) | `unknown` (дефолт), `in_stock`, `out_of_stock`, `preorder` |
| `stock_quantity`, `rating`, `reviews_count` | int?, numeric(3,2)?, int? | Остаток ≥ 0, рейтинг 0–5 и число отзывов ≥ 0 |
| `is_promoted`, `source` | bool, str(32) | Признак продвижения и источник, дефолты False и `manual` |
| `last_updated_at`, `created_at` | utc | Обновление актуальных данных и создание, дефолты ORM |

## `recommendations`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `gift_idea_id`, `product_offer_id` | int | FK `gift_ideas.id` CASCADE и `product_offers.id` |
| `relevance_score`, `budget_score`, `delivery_score` | smallint? | Баллы 0–100 |
| `recommendation_reason`, `rank_position` | text?, int | Обоснование и ранг > 0, уникальный внутри идеи |
| `price_at_recommendation`, `currency` | bigint, str(3) | Снимок цены ≥ 0, дефолт RUB |
| `delivery_date_at_recommendation` | date? | Снимок известной даты доставки |
| `recommendation_type` | str(24) | `best_match` (дефолт), `lowest_price`, `fastest_delivery`, `original_gift`, `local_brand` |
| `created_at` | utc | Время рекомендации |

## `favorites`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `user_id`, `product_offer_id` | int | FK `users.id` и `product_offers.id` CASCADE, пара уникальна |
| `created_at` | utc | Время добавления |

## `user_sessions`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `user_id`, `guest_id` | int?, str(64)? | FK `users.id` CASCADE или непрозрачный гостевой идентификатор. Указан ровно один |
| `started_at`, `ended_at` | utc, utc? | Начало (дефолт ORM) и завершение ≥ начала |
| `device_type`, `traffic_source` | str(32)?, str(80)? | Тип устройства и канал привлечения |
| `utm_source`, `utm_medium`, `utm_campaign` | str(120)? | UTM-метки |

## `analytics_events`

| Поле | Тип | Значение и ограничения |
|---|---|---|
| `event_id`, `event_type` | str(64) | Ключ дедупликации UNIQUE и имя события |
| `user_id`, `session_id`, `gift_request_id` | int? | FK `users.id`, `user_sessions.id`, `gift_requests.id` CASCADE |
| `entity_type`, `entity_id` | str(64)?, int? | Тип и ID аналитического контекста. Указываются парой |
| `properties` | json? | Свойства события |
| `occurred_at` | utc | Время события, дефолт ORM |

Параметры будущих сущностей описаны в [целевой схеме](schema.md#этап-2).
