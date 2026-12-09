# ER-диаграммы MVP

Таблицы, которые связывают несколько частей схемы, показаны в каждой нужной диаграмме. Полный состав полей приведён в [словаре данных](data_dictionary.md).

## Аккаунты, получатели и ИИ-диалоги

```mermaid
erDiagram
    users ||..o| user_settings : configures
    users ||..o{ recipients : owns
    users |o..o{ user_sessions : opens
    users |o..o{ ai_conversations : owns
    user_sessions |o..o{ ai_conversations : owns_guest_dialog
    recipients |o..o{ ai_conversations : provides_context
    recipients ||..o{ recipient_interests : has
    interests ||..o{ recipient_interests : describes
    recipients ||..o{ recipient_preferences : has
    ai_conversations ||..o{ ai_messages : contains

    users {
        int id PK
        string email UK
        string username UK
        string role
    }
    user_settings {
        int id PK
        int user_id FK, UK
        string timezone
        string currency
    }
    recipients {
        int id PK
        int user_id FK
        string name
        date birth_date
    }
    interests {
        int id PK
        string category
        string name
    }
    recipient_interests {
        int id PK
        int recipient_id FK
        int interest_id FK
        smallint weight
        smallint confidence
    }
    recipient_preferences {
        int id PK
        int recipient_id FK
        string preference_type
        string value
    }
    user_sessions {
        int id PK
        int user_id FK
        string guest_id
    }
    ai_conversations {
        int id PK
        int user_id FK
        int guest_session_id FK
        int recipient_id FK
        string status
    }
    ai_messages {
        int id PK
        int conversation_id FK
        string role
        datetime created_at
    }
```

`ai_conversations` принадлежит либо пользователю, либо гостевой сессии. Составной FK `(recipient_id, user_id)` сверяет владельца профиля.

## Запросы, каталог и рекомендации

```mermaid
erDiagram
    users |o..o{ gift_requests : owns
    user_sessions |o..o{ gift_requests : owns_guest_request
    recipients |o..o{ gift_requests : provides_context
    ai_conversations |o..o{ gift_requests : informs
    gift_requests ||..o{ gift_ideas : generates
    product_categories |o..o{ product_categories : contains
    product_categories |o..o{ gift_ideas : classifies
    product_categories |o..o{ products : classifies
    products ||..o{ product_offers : has
    marketplaces ||..o{ product_offers : lists
    gift_ideas ||..o{ recommendations : ranks
    product_offers ||..o{ recommendations : appears_in
    product_offers ||..o{ favorites : appears_in
    users ||..o{ favorites : saves

    gift_requests {
        int id PK
        int user_id FK
        int guest_session_id FK
        int recipient_id FK
        int conversation_id FK
        json structured_requirements
    }
    gift_ideas {
        int id PK
        int gift_request_id FK
        int category_id FK
        int rank_position
    }
    product_categories {
        int id PK
        int parent_id FK
        string slug UK
    }
    products {
        int id PK
        int category_id FK
        string barcode UK
        string model
    }
    marketplaces {
        int id PK
        string name UK
    }
    product_offers {
        int id PK
        int product_id FK
        int marketplace_id FK
        string external_offer_id
        bigint price
    }
    recommendations {
        int id PK
        int gift_idea_id FK
        int product_offer_id FK
        bigint price_at_recommendation
        int rank_position
    }
    favorites {
        int id PK
        int user_id FK
        int product_offer_id FK
    }
```

`gift_requests` принадлежит либо пользователю, либо гостевой сессии. Составные FK к диалогу используют `user_id` или `guest_session_id`. Составной FK к получателю использует `user_id`.

## Аналитика

```mermaid
erDiagram
    users |o..o{ user_sessions : opens
    users |o..o{ analytics_events : triggers
    user_sessions |o..o{ analytics_events : groups
    gift_requests |o..o{ analytics_events : contextualizes

    user_sessions {
        int id PK
        int user_id FK
        string guest_id
        datetime started_at
    }
    analytics_events {
        int id PK
        string event_id UK
        int user_id FK
        int session_id FK
        int gift_request_id FK
        string event_type
        datetime occurred_at
    }
```
