# Eye — «Глаз Твича»

Go-сервис для периодического сбора активных стримов и их зрителей (чатеров) с сохранением в PostgreSQL и кэшированием данных пользователей в Redis.

> **Заметка автора:** «Глаз Твича» — программа, которая регулярно проверяет стримы по тегу `Vtuber` на русском языке на Twitch, парсит всех зрителей и сохраняет их в базу данных PostgreSQL.

## Архитектура

- `main.go` — точка входа. Запускает пулы горутин:
  - 8 воркеров `streams` (`StreamsParseThreadPoolSize`) — загружают зрителей стрима через `viewers.ForceLoad`;
  - 16 воркеров `users` (`UsersParseThreadPoolSize`) — читают кэш/загружают данные пользователей и пишут `viewer_parse`;
  - в бесконечном цикле каждые 10 минут: `streams.ForceLoad()` → запись `parse_data`/`stream_parse` → постановка стримов в очередь → обработка зрителей.
- `loader/` (`loader.go`) — низкоуровневый HTTP-клиент GraphQL с повторными попытками.
- `streams/` (`loader.go`) — загрузка активных стримов (язык `RU`, тег `Vtuber`, сортировка `RECENT`, по 30 на страницу).
- `viewers/` (`loader.go`) — загрузка чатеров канала (`moderators`, `viewers`, `vips`) с повторами при блокировке API и накоплением результатов.
- `users/` (`loader.go`) — загрузка данных пользователя по логину (ID, логин, аватар, даты, описание, язык).
- `database/` (`saver.go`) — подключение к PostgreSQL (`pgx/v5`) и Redis (`go-redis/v9`), операции записи и кэширования.
- `data.go`, `database_data.go` — структуры GraphQL-ответов и данных БД (в `main.go` фактически используются структуры подпакетов и `data.go`; `database_data.go` дублирует структуры из `database`).

## Пакеты

### `database`

Пакет `database` для работы с PostgreSQL и Redis. Содержимое `database/saver.go`:

- `NewSaver(ctx, user, password, host, port, database, redisHost, redisPort, redisPassword)` — создаёт подключения к PostgreSQL (`pgx/v5`) и Redis (`go-redis/v9`);
- `Close()` — закрывает оба подключения;
- `SaveParseData(t)` — вставляет запись в `parse_data` и возвращает `ParseData`;
- `SaveStreamParse(...)` — вставляет запись в `stream_parse` и возвращает `StreamParse`;
- `SaveViewParse(...)` — вставляет запись в `viewer_parse` и возвращает `ViewerParse`;
- `ReadUserData(login)` — читает закэшированные данные пользователя из Redis (`UserData`);
- `CacheUserData(userData)` — сохраняет данные пользователя в Redis на 24 часа.

Константы:

- `CreateQuery` — SQL создания таблиц `parse_data`, `stream_parse`, `viewer_parse`;
- `DeleteAllQuery` — SQL удаления таблиц (`DROP TABLE`).

Все операции записи защищены мьютексом `Saver.mu`, так как вызываются из нескольких горутин.

> **Важно:** в текущем коде `CreateQuery` и `DeleteAllQuery` нигде не выполняются (в том числе при старте в `NewSaver`/`main.go`), поэтому таблицы нужно создать вручную. Кроме того, `CacheUserData` в текущем `main.go` не вызывается: кэш Redis фактически не заполняется, вызывается только `ReadUserData`.

### `loader`

Пакет `loader` — низкоуровневый HTTP-клиент для Twitch GraphQL API с повторными попытками. Содержимое `loader/loader.go`:

- константы `ApiUrl = "https://gql.twitch.tv/gql"`, `ApiClientID = "kd1unb4b3q4t58fwlpcbzcbnm76a8fp"`, `MaxRetries = 5`, `RetryWait = 3s`;
- `LoadOnce(body io.Reader) ([]byte, error)` — один POST-запрос к GraphQL API: устанавливает заголовки `Content-Type: text/plain;charset=UTF-8` и `Client-ID`, проверяет статус 200, разбирает ответ и ошибки GraphQL (`errors`); таймаут HTTP-клиента — 3 секунды;
- `LoadWithRetries(body io.Reader) ([]byte, error)` — до 5 попыток с задержкой `RetryWait` между ними.

Пакет используется подпакетами `streams`, `users`, `viewers`. Тело запроса (`io.Reader`) — JSON с `query` и `variables`. При ошибке/не 200/наличии `errors` возвращается ошибка.

### `streams`

Пакет `streams` загружает активные стримы через Twitch GraphQL. Содержимое `streams/loader.go`:

- структуры запроса/ответа GraphQL (`VtubersPageQuery`, `VtubersPageRequest`, `VtubersPageResponse`, `StreamData`);
- `VtubersPageQuery` — запрос `streams(first, options, after)` с полями `id`, `viewersCount`, `previewImageURL`, `broadcaster { id, login, broadcastSettings { title } }`;
- `ForceLoad() []StreamData` — постраничная загрузка всех страниц (`first = 30`, `options`: язык `RU`, тег `Vtuber`, сортировка `RECENT`) с использованием `loader.LoadWithRetries`. При ошибке загрузки страницы возвращает уже собранные данные; при ошибке подготовки тела или разбора JSON/GraphQL — паникует (`log.Panicf`/`log.Panic`).

Выходные данные `StreamData`: `ID`, `ViewersCount`, `PreviewImageURL`, `BroadcasterID`, `BroadcasterLogin`, `Title`. Используется в `main.go` в бесконечном цикле сбора.

### `users`

Пакет для загрузки данных пользователя Twitch по логину.

> **Несоответствие:** в файле `users/loader.go` объявлен `package streams` (не `users`). В `Eye/main.go` пакет импортируется с алиасом `users`, поэтому сборка работает, но имя пакета не совпадает с каталогом.

Содержимое `users/loader.go`:

- `UserQuery` — GraphQL-запрос `user(id, login, lookupType: ALL)` с полями `id`, `login`, `profileImageURL`, `createdAt`, `updatedAt`, `deletedAt`, `description`, `settings { preferredLanguageTag }`;
- `ForceLoad(login string) UserData` — загружает данные пользователя через `loader.LoadWithRetries`. При ошибке сети возвращает заглушку (`ID = 0`, `Login = login`, `Language = "UNDEF"`, `CreatedAt = now`). При ошибке разбора или ошибках GraphQL — паникует. Если ID не удалось преобразовать в число, логирует предупреждение и использует `ID = 0`.

Выходные данные `UserData`: `ID`, `Login`, `ProfileImageURL`, `CreatedAt`, `UpdatedAt`, `DeletedAt`, `Description`, `Language`. Используется в `main.go` для записи `viewer_parse` (с проверкой кэша Redis в `database.Saver`).

### `viewers`

Пакет `viewers` загружает список зрителей/чатеров канала Twitch. Содержимое `viewers/loader.go`:

- `ViewersPageQuery` — GraphQL-запрос `user(login, lookupType: ALL) { channel { chatters { count, moderators { login }, viewers { login }, vips { login } } } }`;
- `RepeatAmount = 15`, `Timeout = 2s` — параметры повторов при блокировке chatters API;
- `loadPage(login)` — загружает страницу чатеров; если API вернул `count == 0` (признак блокировки) или произошла сетевая ошибка, ждёт `Timeout` и повторяет до `RepeatAmount` раз; при неудаче возвращает пустую структуру;
- `ForceLoad(login string) []string` — многократно вызывает `loadPage` и накапливает уникальные логины модераторов, зрителей и VIP до тех пор, пока список не перестанет расти.

Возвращает слайс логинов чатеров (`[]string`). Используется в `main.go` в воркерах стримов; каждый логин затем ставится в очередь воркеров пользователей.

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

Таблицы описаны в константе `CreateQuery` в `database/saver.go` (но автоматически не создаются — см. примечание выше):

- `parse_data (parse_id, time)` — запуск парсинга;
- `stream_parse (stream_parse_id, parse_id, stream_id, title, preview_image_url, viewers_count, broadcaster_id, broadcaster_login)` — стрим на момент парсинга;
- `viewer_parse (viewer_parse_id, stream_parse_id, user_id, login, profile_image_url, created_at, updated_at, deleted_at, description, language)` — зритель стрима.

Связи: `stream_parse.parse_id → parse_data.parse_id`, `viewer_parse.stream_parse_id → stream_parse.stream_parse_id`.

Redis используется как кэш `UserData` по ключу `login` с TTL 24 часа (методы `ReadUserData` / `CacheUserData`; на практике сейчас вызывается только чтение, кэш не заполняется).

## Запуск

Через Docker Compose (поднимает PostgreSQL 17, Redis и приложение):

```bash
cd Eye
docker compose up --build -d
```

Локальная сборка:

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
