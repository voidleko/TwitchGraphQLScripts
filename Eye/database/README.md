# Eye/database

Пакет `database` для работы с PostgreSQL и Redis.

## Содержимое

`saver.go`:

- `NewSaver(ctx, user, password, host, port, database, redisHost, redisPort, redisPassword)` — создаёт подключения к PostgreSQL (`pgx/v5`) и Redis (`go-redis/v9`);
- `Close()` — закрывает оба подключения;
- `SaveParseData(t)` — вставляет запись в `parse_data` и возвращает `ParseData`;
- `SaveStreamParse(...)` — вставляет запись в `stream_parse` и возвращает `StreamParse`;
- `SaveViewParse(...)` — вставляет запись в `viewer_parse` и возвращает `ViewerParse`;
- `ReadUserData(login)` — читает закэшированные данные пользователя из Redis (`UserData`, TTL 24 часа);
- `CacheUserData(userData)` — сохраняет данные пользователя в Redis на 24 часа.

Константы `CreateQuery` (создание таблиц `parse_data`, `stream_parse`, `viewer_parse`) и `DeleteAllQuery` (удаление таблиц).

Все операции записи защищены мьютексом `Saver.mu`, так как вызываются из нескольких горутин.

## Схема таблиц

- `parse_data`: `parse_id`, `time`;
- `stream_parse`: `stream_parse_id`, `parse_id` → `parse_data`, `stream_id`, `title`, `preview_image_url`, `viewers_count`, `broadcaster_id`, `broadcaster_login`;
- `viewer_parse`: `viewer_parse_id`, `stream_parse_id` → `stream_parse`, `user_id`, `login`, `profile_image_url`, `created_at`, `updated_at`, `deleted_at`, `description`, `language`.

## Примечание

Кэширование в Redis реализовано методами `ReadUserData`/`CacheUserData`; в текущем `main.go` вызывается только чтение `ReadUserData`.
