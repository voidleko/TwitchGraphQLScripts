# Документация TwitchGraphQLScripts

Репозиторий содержит набор скриптов и сервисов для работы с внутренним GraphQL API Twitch (`https://gql.twitch.tv/gql`), а также инструменты аналитики аудитории стримеров и витуберов.

## Содержание

- [Обзор репозитория](#обзор-репозитория)
- [Структура проекта](#структура-проекта)
- [Общие сведения о GraphQL API](#общие-сведения-о-graphql-api)
- [Python-утилиты (`util/`)](#python-утилиты-util)
- [Ноутбуки аналитики (`Twitch/`, `Vtubers/`, `EyeAnalytics/`, `loader/`)](#ноутбуки-аналитики)
- [Сервис `loader` (Go)](#сервис-loader-go)
- [Сервис `Eye` (Go)](#сервис-eye-go)
- [Данные и кэши](#данные-и-кэши)
- [Требования и окружение](#требования-и-окружение)
- [Известные особенности](#известные-особенности)
- [Дополнительная документация](#дополнительная-документация)

## Обзор репозитория

Проект состоит из нескольких независимых частей:

| Компонент | Язык | Назначение |
| --- | --- | --- |
| `util/` | Python | Библиотека для запросов к Twitch GraphQL: фолловеры, подписки, данные пользователя |
| `Twitch/` | Jupyter | Примеры аналитики фолловеров и пользователей |
| `Vtubers/` | Python/Jupyter | Анализ аудитории русскоязычных витуберов: уникальность, кластеризация, графики |
| `loader/` | Go + SQLite + Jupyter | Долгоживущий сборщик витуберов и их зрителей (чатеров) |
| `Eye/` | Go + PostgreSQL + Redis | Сервис периодического сбора стримов и зрителей с сохранением в БД и кэшированием пользователей |
| `EyeAnalytics/` | Jupyter | Аналитика данных, собранных сервисом `Eye`, и кластеризация стримеров |

## Структура проекта

```text
.
├── DOCUMENTATION.md          # этот файл
├── README.md                 # краткое описание (EN)
├── RU_README.md              # краткое описание (RU)
├── LICENSE
├── util/                     # Python-клиент Twitch GraphQL
│   ├── api.py                # URL и Client-ID GraphQL API
│   ├── data.py               # датаклассы и парсеры ответов
│   ├── followers.py          # загрузка фолловеров стримера
│   ├── following.py          # загрузка подписок пользователя
│   └── userdata.py           # загрузка данных пользователя
├── Twitch/                   # ноутбуки по аналитике Twitch
├── Vtubers/                  # аналитика витуберов
│   ├── vtube_analytics.ipynb # основной ноутбук анализа
│   ├── data/                 # списки витуберов и кэш данных
│   └── Graphics/             # сохранённые HTML-графики
├── loader/                   # Go-сервис сбора стримов/зрителей (SQLite)
└── Eye/                      # Go-сервис сбора стримов/зрителей (PostgreSQL + Redis)
    ├── database/             # подключение и сохранение в PostgreSQL/Redis
    ├── loader/               # HTTP-клиент GraphQL с ретраями
    ├── streams/              # загрузка активных стримов
    ├── users/                # загрузка данных пользователя
    └── viewers/              # загрузка зрителей/чатеров стрима
```

Подробные README находятся в каждой подпапке проекта.

## Общие сведения о GraphQL API

Все компоненты используют один и тот же внутренний endpoint Twitch GraphQL:

- URL: `https://gql.twitch.tv/gql`
- `Client-ID`: `kd1unb4b3q4t58fwlpcbzcbnm76a8fp`
- Метод: `POST`, тело — JSON с полями `query` и `variables`
- Заголовок `Content-Type: text/plain;charset=UTF-8` (в Go-сервисах) или обычный JSON-запрос через `requests` в Python

API не является официальным публичным API Twitch, поэтому запросы могут ограничиваться (rate limit, блокировка chatters API) и менять формат ответа. В сервисах предусмотрены повторные попытки и обработка ошибок GraphQL (`errors`).

## Python-утилиты (`util/`)

Каталог `util/` содержит переиспользуемые модули. Запускать скрипты нужно из каталога `util/` (или добавив его в `sys.path`), поскольку импорты внутри модулей абсолютные (`from data import ...`, `from api import ...`).

### `api.py`

Константы подключения:

```python
API_URL = "https://gql.twitch.tv/gql"
API_CLIENT_ID = "kd1unb4b3q4t58fwlpcbzcbnm76a8fp"
```

### `data.py`

Модели данных и функции разбора ответов:

- `UserData` — `id`, `login`, `created_at`, `deleted_at`, `follows_count`;
- `FollowerData` — `user: Optional[UserData]`, `followed_at: datetime`;
- `json_to_user_data(data)` — преобразование JSON-узла пользователя в `UserData`;
- `json_to_follower_data(data)` — преобразование ребра списка фолловеров/подписок в `FollowerData`.

### `followers.py`

Загружает всех фолловеров стримера постранично (курсор `after`, по 100 записей на страницу).

```bash
cd util
python3 followers.py <streamer>
```

Программный вызов:

```python
from followers import get_followers

followers = get_followers("xkamysh", log=True)  # параметры: log, repeat_times, repeat_delay
```

Параметры `get_followers(streamer, log=False, repeat_times=5, repeat_delay=1.0)`:

- возвращает `List[FollowerData]` или `None` при ошибке загрузки;
- повторяет запрос до `repeat_times` раз с задержкой `repeat_delay` секунд;
- продолжает загрузку, пока `pageInfo.hasNextPage` истинно.

### `following.py`

Загружает список подписок пользователя (на кого подписан пользователь) аналогично `followers.py`.

```bash
cd util
python3 following.py <user>
```

Программный вызов: `get_following(user, log=False, repeat_times=5, repeat_delay=1.0)`.

### `userdata.py`

Загружает краткие данные пользователя по `login` или `id`:

- `get_userdata(id: int, log: bool = False) -> Optional[UserData]`;
- `get_userdata_by_login(login: str, log: bool = False) -> Optional[UserData]`.

```bash
cd util
python3 userdata.py <login>
```

Возвращает `None`, если пользователь не найден.

## Ноутбуки аналитики

### `Twitch/`

- `followers_analytics.ipynb` — пример построения гистограммы дат подписок стримера (использует `util/followers.py`; для импорта нужно добавить `../util` в `sys.path`);
- `userdata.ipynb` — исследование пользователей Twitch: бинарный поиск диапазона существующих ID аккаунтов, анализ подписок.

### `Vtubers/`

Основной ноутбук `vtube_analytics.ipynb` содержит анализ русскоязычных витуберов:

- загрузка списка витуберов из `data/vtubers.txt` (формат: `id # login`, строки с `#` без ID игнорируются);
- загрузка фолловеров с кэшированием в CSV (`data/.temp/followers_<год>_<месяц>_<день>.csv`);
- графики роста аудитории, уникальных фолловеров, живой аудитории;
- метрики уникальности витуберов (доля фолловеров, подписанных только на одного/несколько витуберов);
- кластеризация витуберов по векторам фолловеров (`DBSCAN`, `HDBSCAN`, `TSNE`);
- загрузка метаданных сообщений/видео в `data/.temp/message`, `data/.temp/video`, `data/.temp/videos`;
- сохранение интерактивных графиков в `Vtubers/Graphics/`.

### `EyeAnalytics/`

`main.ipynb` подключается к PostgreSQL с данными сервиса `Eye`, выгружает таблицы `parse_data`, `stream_parse`, `viewer_parse`, строит векторы стримеров по зрителям и кластеризует стримеров (`TSNE`, `HDBSCAN`/`DBSCAN`). SQL-примеры запросов приведены в первых ячейках ноутбука. Файлы `dumpfile-*` — дампы/выгрузки (игнорируются `.gitignore`).

### `loader/main.ipynb`

Интерактивные примеры GraphQL-запросов, которые легли в основу Go-сервиса `loader`: загрузка витуберов и их фолловеров, зрителей стрима, данных пользователя.

## Сервис `loader` (Go)

Расположен в `loader/`. Это монолитный Go-сервис (`package main`) с бесконечным циклом сбора:

1. Создаёт/проверяет SQLite-базу `./database.db` (таблицы `users` и `viewers`).
2. Загружает активные стримы с тегом `Vtuber`, языком `RU`, сортировкой `RECENT` (постранично по 30).
3. Добавляет в таблицу `users` стримеров с числом фолловеров больше `MinFollowers = 500`.
4. Для каждого такого стрима загружает зрителей (чатеров) и дописывает их в таблицу `viewers`.
5. Повторяет цикл каждые `SleepWait = 5` минут.

### Схема SQLite

```sql
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(20) NOT NULL PRIMARY KEY,
    viewersCount INTEGER NOT NULL,
    login VARCHAR(20) NOT NULL,
    followersCount INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS viewers (
    login VARCHAR(20) NOT NULL,
    streamerId VARCHAR(20) NOT NULL,
    time VARCHAR(20) NOT NULL
);
```

### Файлы

- `loader.go` — точка входа `main()`, цикл сбора, запись стримеров и зрителей;
- `gql.go` — тексты GraphQL-запросов;
- `data.go` — структуры ответов API;
- `database.go` — инициализация SQLite;
- `vtubers_page.go` — постраничная загрузка стримов и фильтрация по фолловерам;
- `stream_viewers.go` — загрузка и накопление списка зрителей стрима;
- `util.go` — HTTP-клиент с ретраями (`MaxRetries = 5`, `RetryWait = 3s`);
- `data.txt` — сохранённая таблица/выгрузка (не используется кодом напрямую);
- `main.ipynb` — исследовательские запросы;
- `Dockerfile`, `docker-compose.yml` — контейнеризация с монтированием `database.db`.

### Запуск

Локально (нужен CGO из-за `go-sqlite3`):

```bash
cd loader
go mod download
CGO_ENABLED=1 go run .
```

Через Docker:

```bash
cd loader
docker compose up --build -d
```

## Сервис `Eye` (Go)

Расположен в `Eye/`. Многопоточный сборщик данных о стримах и их зрителях с сохранением в PostgreSQL и кэшированием пользователей в Redis.

### Архитектура

- `main.go` — точка входа, пулы горутин:
  - `StreamsParseThreadPoolSize = 8` — обработка стримов и загрузка зрителей;
  - `UsersParseThreadPoolSize = 16` — загрузка/кэширование данных пользователей;
  - цикл каждые 10 минут: `streams.ForceLoad()` → сохранение `parse_data` и `stream_parse` → постановка стримов в очередь → для каждого чатера сохранение `viewer_parse`.
- `loader/loader.go` — HTTP-запрос к GraphQL с ретраями (`MaxRetries = 5`, `RetryWait = 3s`);
- `streams/loader.go` — загрузка активных стримов (RU, тег `Vtuber`, `RECENT`, по 30 на страницу) с ID, зрителями, превью, broadcaster ID/login, заголовком;
- `viewers/loader.go` — загрузка чатеров канала (`moderators`, `viewers`, `vips`) с повторами при блокировке API (`RepeatAmount = 15`, `Timeout = 2s`) и объединением результатов до прекращения прироста;
- `users/loader.go` — загрузка данных пользователя по `login` (ID, login, аватар, даты, описание, язык);
- `database/saver.go` — подключение к PostgreSQL (`pgx/v5`) и Redis (`go-redis/v9`), создание таблиц и операции записи/кэширования;
- `data.go`, `database_data.go` — структуры данных GraphQL и БД.

### Переменные окружения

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

### Схема PostgreSQL

Таблицы создаются константой `CreateQuery` в `database/saver.go`:

- `parse_data` — один запуск парсинга (`parse_id`, `time`);
- `stream_parse` — стрим на момент парсинга (`stream_parse_id`, `parse_id`, `stream_id`, `title`, `preview_image_url`, `viewers_count`, `broadcaster_id`, `broadcaster_login`);
- `viewer_parse` — зритель/чатер стрима (`viewer_parse_id`, `stream_parse_id`, `user_id`, `login`, `profile_image_url`, `created_at`, `updated_at`, `deleted_at`, `description`, `language`).

Связи: `stream_parse.parse_id → parse_data.parse_id`, `viewer_parse.stream_parse_id → stream_parse.stream_parse_id`.

Redis используется как кэш данных пользователей по ключу `login` с TTL 24 часа (`ReadUserData` / `CacheUserData`).

### Запуск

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

## Данные и кэши

- `Vtubers/data/vtubers.txt` — основной список витуберов: `twitch_id # login` (строки-комментарии игнорируются);
- `Vtubers/data/vtubers_old.txt`, `vtubers_old2.txt` — предыдущие версии списков (в old — логины, в old2 — `id # login`);
- `Vtubers/data/.temp/` — большой локальный кэш (CSV фолловеров, JSON сообщений/видео); как правило, не коммитится полностью и занимает десятки гигабайт;
- `Vtubers/Graphics/` — сохранённые HTML-графики;
- `loader/database.db` — SQLite-база сервиса `loader` (большая, игнорируется git);
- `EyeAnalytics/dumpfile-*` — дампы данных (игнорируются git).

## Требования и окружение

- Python 3.10+ (используются `dataclasses`, `typing`, `Optional`, f-строки; в виртуальном окружении проекта — Python 3.14);
- Python-пакеты для ноутбуков: `requests`, `numpy`, `pandas`, `matplotlib`, `plotly`, `scikit-learn`, `psycopg2`, `ipykernel`;
- Go 1.25.5 (см. `go.mod` в `loader/` и `Eye/`);
- для `loader`: SQLite (драйвер `github.com/mattn/go-sqlite3`, требуется CGO и компилятор C);
- для `Eye`: PostgreSQL 17 и Redis (или Docker Compose);
- Docker и Docker Compose — опционально для запуска Go-сервисов.

## Известные особенности

- Оба Go-сервиса используют неофициальный GraphQL API Twitch с захардкоженным публичным `Client-ID`; возможны ограничения и блокировки.
- В `Eye/main.go` для сохранения пользователей используется `database.UserData`, а `CacheUserData` в текущем коде не вызывается — кэш Redis читается в `ReadUserData`; при отсутствии записи данные загружаются заново.
- В `Eye/users/loader.go` объявлен `package streams` (при импорте в `main.go` используется алиас `users`); это не мешает сборке, но имя пакета отличается от имени каталога.
- В `Eye/database_data.go` и `Eye/data.go` есть дублирующиеся структуры; фактически используются структуры из соответствующих подпакетов и `data.go`.
- В `util/following.py` запрос формирует поле `follows`, но разбор ответа обращается к `data['data']['user']['followers']`; при использовании стоит проверить/исправить ключ на `follows`.
- Ноутбуки содержат исследовательский код с закомментированными путями и ручными настройками (имена стримеров, даты, пороги кластеризации); перед запуском их нужно адаптировать под свои данные.
- Большие каталоги данных (`.venv/`, `Vtubers/data/.temp/`, `loader/.venv/`) не являются частью исходного кода и не должны документироваться/коммититься.

## Дополнительная документация

- [README.md](./README.md) — краткое описание на английском;
- [RU_README.md](./RU_README.md) — краткое описание на русском;
- README в подпапках: `Eye/README.md`, `EyeAnalytics/README.md`, `loader/README.md`, `Twitch/README.md`, `util/README.md`, `Vtubers/README.md`, `Vtubers/data/README.md`, `Vtubers/Graphics/README.md`.
