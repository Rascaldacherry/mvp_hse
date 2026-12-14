# Чат подбора подарков

[Открыть чат](http://127.0.0.1:5000/assistant) можно также через «Подобрать подарок» на главной странице Flask.
Статический интерфейс `prototype/` ведёт отдельный демонстрационный диалог.

## Запуск в PowerShell

Сначала подготовьте окружение и БД по [README](../README.md#база-данных-mvp). Достаточно миграции `0001`.
Для первой локальной проверки подойдёт [llama.cpp](https://github.com/ggml-org/llama.cpp/releases)
с [Qwen3 4B Instruct 2507, Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF).
В Windows x64 распакуйте CPU-сборку в `instance/gifty-llm/llama/`, а файл GGUF положите рядом
с этим каталогом в `instance/gifty-llm/`. Если файлы уже есть, переходите к запуску.
Папка `instance/` исключена из Git. В первом терминале из корня проекта запустите модель.

```powershell
.\instance\gifty-llm\llama\llama-server.exe --host 127.0.0.1 --port 8137 --alias qwen3-4b -m .\instance\gifty-llm\Qwen3-4B-Instruct-2507-Q4_K_M.gguf -c 32768 -np 1 --jinja --no-webui --log-disable
```

Во втором терминале проверьте готовность модели и запустите Flask. Этот вариант использует
установленный Chrome и [браузерный адаптер WB](product_search_api.md#поиск-wb-через-chrome).
Для прямого поиска можно пропустить установку Playwright и выбрать `WB_MODE=direct`.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8137/health'
.\.venv\Scripts\python.exe -m pip install -r requirements-wb.txt
$env:APP_ENV = 'development'
$env:DATABASE_URL = 'sqlite:///gifty.sqlite3'
$env:WB_MODE = 'browser'
$env:PRODUCT_SEARCH_LIMIT = '3'
.\.venv\Scripts\python.exe -m flask --app gifty run --host 127.0.0.1
```

Попробуйте начать с «Выбираю подарок сестре», затем сообщите, что она любит рисовать
акварелью, повод — день рождения и бюджет до 3 000 ₽. В браузерном режиме каждая фраза
для WB открывает отдельное временное окно Chrome. Подбор может занять несколько минут.

## Настройки

- `ASSISTANT_PORT` (8137) и `ASSISTANT_MODEL` (`qwen3-4b`) задают порт и имя локальной модели.
  Требуется совместимый с OpenAI Chat Completions сервер с поддержкой
  [Function Calling](https://github.com/ggml-org/llama.cpp/blob/master/docs/function-calling.md)
  и обязательным вызовом одной функции. Запрос модели идёт на `127.0.0.1` напрямую.
  Таймаут сетевой операции составляет 240 секунд.
- `SECRET_KEY` подписывает сессии Flask. В development и тестах по умолчанию используется
  временный ключ на процесс. Для сохранения сессии между перезапусками задайте постоянный
  случайный ключ в окружении. В остальных режимах для работы чата ключ обязателен.
- `PRODUCT_SEARCH_LIMIT`, `PRODUCT_SEARCH_TIMEOUT`, `WB_MODE`, `BHAPI_TOKEN`, `OZON_COOKIE`
  описаны в [контракте поиска](product_search_api.md). Яндекс Маркет появляется в списке
  модели при заданном `YANDEX_MARKET_BHAPI_TOKEN` с доступом к поиску Яндекс Маркета.
  Доступность площадок зависит от источника и региона.

## HTTP и данные

Все запросы с телом используют `Content-Type: application/json`. Для продолжения диалога
клиент возвращает cookie сессии и `conversation_id` из предыдущего ответа.

```powershell
$uri = 'http://127.0.0.1:5000/api/v1/assistant/chat'
$first = Invoke-RestMethod -Uri $uri -Method Post -SessionVariable chat -ContentType 'application/json; charset=utf-8' -Body '{"message":"Нужен подарок сестре"}'
$first.message
$body = @{conversation_id=$first.conversation_id; message='Она любит акварель. День рождения, до 3000 рублей, ищи на Wildberries.'} | ConvertTo-Json
Invoke-RestMethod -Uri $uri -Method Post -WebSession $chat -ContentType 'application/json; charset=utf-8' -Body $body | ConvertTo-Json -Depth 8
```

- `POST /api/v1/assistant/chat` принимает `message` (1–4000 символов), опциональные целые
  `conversation_id` и `recipient_id`. Без ID диалога создаётся новый. Получатель фиксируется
  в начале. Диалог ограничен 20 000 символов истории вместе с входящим сообщением.
- В гостевом режиме используется отдельная `UserSession`. Для выбора профиля войдите
  с логином и паролем существующего аккаунта через «Войти» или
  `POST /api/v1/assistant/session` с `username` и `password`. Для выхода используйте
  `DELETE /api/v1/assistant/session` с телом `{}`. У статического прототипа отдельные данные.
- При включённой `UserSettings.ai_personalization_enabled` на странице доступны свои получатели.
  Локальная модель учитывает возраст, отношения, описание, интересы, предпочтения и бюджет
  выбранного профиля. При каждом продолжении сервер заново проверяет доступ.
- В `AIConversation` и `AIMessage` сохраняются реплики, в том числе названия выбранных
  товаров и обоснования. Полный ответ поиска и вызовы функций в БД не записываются.
  Перезагрузка страницы открывает новый диалог. Регистрации и списка истории в этом чате нет.

Ответ содержит `status`, `message`, `conversation_id`, `recommendations`, `search_attempts`
и `failed_marketplaces`. При HTTP 200 возможны `clarification`, `recommendations` и `empty`.
При частичном сбое сохраняются успешные товары. Полный отказ поиска даёт HTTP 502
и `status=error`. Для прочих ошибок возвращается объект `error` с `code` и `message`.
HTTP 404 означает недоступный профиль или диалог, 409 — конфликт или переполнение истории,
502 — некорректный ответ модели, 503 — недоступность модели, БД или конфигурации сессий.

## Вызовы функций

Модель выбирает недостающую деталь через `ask_question` или вызывает `search_products`.
Инструмент принимает `queries`, `marketplaces`, `budget_min` и `budget_max` (целые копейки RUB
или `null` для пропущенной границы), `characteristics` (до восьми обязательных слов или фраз).
Поисковый сервис получает фразы, площадки и лимит. Инструмент фильтрует результат по цене
и наличию всех обязательных фраз в названии или бренде без учёта регистра и различия е/ё.
Остальные пожелания модель учитывает при формировании запросов и оценке кандидатов.

На каждое сообщение разрешено до трёх поисков с новыми фразами при неизменных ограничениях.
В контекст попадает до 16 новых кандидатов за попытку, по очереди из выдач по фразам и магазинам.
Модель получает локальные ссылки вида `p1`, выбирает до трёх через `select_products` и пишет
персональный сценарий использования. При пустом выборе сервер запрашивает новые фразы.
Каждый элемент `recommendations` содержит `reason` и исходный `product`.
Цена, условие оплаты, название, рейтинг и URL берутся из инструмента. Поле наличия у
источников отсутствует. Уточняйте цену и доступность на площадке.
