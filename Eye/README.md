# Eye

Go-сервис для периодического сбора активных стримов и их зрителей (чатеров) с сохранением в PostgreSQL и кэшированием данных пользователей в Redis.

## Архитектура

- `main.go` — точка входа. Запускает пулы горутин:
  - 8 воркеров `streams` (`StreamsParseThreadPoolSize`) — загружают зрителей стрима;
  - 16 воркеров `users` (`UsersParseThreadPoolSize`) — загружают/кэшируют данные пользователей и пишут `viewer_parse`;
  - в бесконечном цикле каждые 10 минут: загрузка стримов → запись `parse_data`/`stream_parse` → обработка зрителей.
- `loader/` — HTTP-клиент GraphQL с ретраями (`MaxRetries = 5`, `RetryWait = 3s`).
- `streams/` — загрузка активных стримов (RU, тег `Vtuber`, `RECENT`, по 30 на страницу).
- `viewers/` — загрузка чатеров канала (`moderators`, `viewers`, `vips`) с повторами при блокировке API и накоплением результатов.
- `users/` — загрузка данных пользователя по логину (ID, логин, аватар, даты, описание, язык).
- `database/` — подключение к PostgreSQL (`pgx/v5`) и Redis (`go-redis/v9`), создание таблиц, запись и кэширование.
- `data.go`, `database_data.go` — структуры GraphQL и БД.

## Переменные окружения

| Переменная | Назначение |
| --- | --- |
| `EYE_OF_VOIDLEKO_DATABASE_USER` | пользователь PostgreSQL |
| `EYE_OF_VOIDLEKO_DATABASE_PASSWORD` | пароль PostgreSQL |
| `EYE_OF_VOIDLEKO_DATABASE_HOST` | хост PostgreSQL |
| `EYE_OF_VOIDLEKO_DATABASE_PORT` | порт PostgreSQL |
| `EYE_OF_VOIDLEKO_DATABASE_DNAME` | имя базы данных |
| `EYE_OF_VOIDLEKO_REDIS_HOST` | хост Redis |
| `EYE_OF_VOIDLEKO_REDIS_PORT` | порт Redis |
| `EYE_OF_VOIDLEKO_REDIS_PASSWORD` | пароль Redis |

## Схема PostgreSQL

Создаётся при старте через `database.CreateQuery`:

- `parse_data (parse_id, time)` — запуск парсинга;
- `stream_parse (stream_parse_id, parse_id, stream_id, title, preview_image_url, viewers_count, broadcaster_id, broadcaster_login)` — стрим на момент парсинга;
- `viewer_parse (viewer_parse_id, stream_parse_id, user_id, login, profile_image_url, created_at, updated_at, deleted_at, description, language)` — зритель стрима.

Redis хранит кэш `UserData` по ключу `login` с TTL 24 часа.

## Запуск

Через Docker Compose (PostgreSQL 17, Redis, приложение):

```bash
cd Eye
docker compose up --build -d
```

Локально:

```bash
cd Eye
go mod download
go build -o app .
# задать переменные окружения и запустить ./app
```

## Подпапки

- `database/` — работа с PostgreSQL и Redis;
- `loader/` — GraphQL HTTP-клиент;
- `streams/` — загрузка стримов;
- `users/` — загрузка пользователей;
- `viewers/` — загрузка зрителей/чатеров.
