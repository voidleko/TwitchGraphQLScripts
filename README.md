# TwitchGraphQLScripts

Репозиторий содержит набор скриптов, сервисов и ноутбуков для работы с внутренним GraphQL API Twitch (`https://gql.twitch.tv/gql`), сбора данных о стримах и зрителях, а также анализа аудитории стримеров и русскоязычных витуберов.

## Содержание

- [Заметки автора](#заметки-автора)
- [Обзор репозитория](#обзор-репозитория)
- [Структура проекта](#структура-проекта)
- [Общие сведения о GraphQL API](#общие-сведения-о-graphql-api)
- [Сервис `Eye` (Go)](#сервис-eye-go)
- [Аналитика `EyeAnalytics`](#аналитика-eyeanalytics)
- [Аналитика `VtuberFollowers`](#аналитика-vtuberfollowers)
- [Данные и кэши](#данные-и-кэши)
- [Требования и окружение](#требования-и-окружение)
- [Известные особенности и несоответствия](#известные-особенности-и-несоответствия)
- [Документация](#документация)

## Заметки автора

- **`Eye/`** — «Глаз Твича»: программа, которая регулярно проверяет стримы по тегу `Vtuber` на русском языке на Twitch, парсит всех зрителей и сохраняет их в базу данных PostgreSQL.
- **`EyeAnalytics/`** — папка для анализа собранных данных. В ней сохраняются дампы базы данных в разные моменты времени работы скрипта `Eye` на внешнем сервере. После дампа база данных полностью чистилась.
- **`VtuberFollowers/`** — папка с анализом всех фолловеров всех рувитуберов (русскоязычных витуберов).

## Обзор репозитория

| Компонент | Язык | Назначение |
| --- | --- | --- |
| `Eye/` | Go + PostgreSQL + Redis | «Глаз Твича»: периодический сбор активных стримов по тегу `Vtuber` (язык `RU`) и их зрителей/чатеров с сохранением в PostgreSQL; Redis используется для кэширования данных пользователей |
| `EyeAnalytics/` | Jupyter (Python) | Анализ данных, собранных сервисом `Eye`: дампы БД в разные моменты работы, кластеризация стримеров по зрителям |
| `VtuberFollowers/` | Python/Jupyter | Анализ аудитории русскоязычных витуберов: фолловеры, уникальность, кластеризация, графики; Python-утилиты для запросов к Twitch GraphQL и тесты |

## Структура проекта

```text
.
├── README.md                        # этот файл (основная документация)
├── LICENSE
├── Eye/                             # Go-сервис «Глаз Твича» (PostgreSQL + Redis)
│   ├── README.md                    # документация сервиса и всех его пакетов
│   ├── main.go                      # точка входа, пулы горутин, цикл парсинга
│   ├── data.go                      # структуры GraphQL-ответов
│   ├── database_data.go             # структуры данных БД (дублируют структуры пакетов)
│   ├── go.mod, go.sum
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── database/                    # подключение к PostgreSQL/Redis, запись и кэш
│   │   └── saver.go
│   ├── loader/                      # HTTP-клиент GraphQL с ретраями
│   │   └── loader.go
│   ├── streams/                     # загрузка активных стримов
│   │   └── loader.go
│   ├── users/                       # загрузка данных пользователя
│   │   └── loader.go                # внимание: объявлен package streams
│   └── viewers/                     # загрузка зрителей/чатеров канала
│       └── loader.go
├── EyeAnalytics/                    # анализ данных сервиса Eye
│   ├── README.md
│   ├── main.ipynb                   # ноутбук анализа
│   ├── .gitignore                   # игнорирует dumpfile-*
│   └── dumpfile-*                   # дампы БД (большие, не коммитятся)
└── VtuberFollowers/                 # анализ всех фолловеров всех рувитуберов
    ├── README.md                    # документация: данные, утилиты, графики
    ├── vtube_analytics.ipynb        # основной ноутбук анализа
    ├── data/
    │   ├── .gitignore               # каталог .temp полностью игнорируется
    │   ├── .temp/                   # локальный кэш: CSV фолловеров, JSON сообщений/видео
    │   ├── vtubers.txt              # актуальный список витуберов: id # login
    │   ├── vtubers_old.txt          # старый список (только логины)
    │   └── vtubers_old2.txt         # промежуточный список: id # login
    ├── Graphics/                    # сохранённые интерактивные HTML-графики
    └── util/                        # Python-клиент Twitch GraphQL
        ├── api.py                   # API_URL, API_CLIENT_ID
        ├── data.py                  # UserData, FollowerData, парсеры JSON
        ├── followers.py             # загрузка фолловеров стримера
        ├── following.py             # загрузка подписок пользователя
        ├── userdata.py              # загрузка данных пользователя
        └── tests/                   # pytest-тесты (unit + один real-тест)
```

Документация есть только в корневой папке и её прямых подпапках: `README.md`, `Eye/README.md`, `EyeAnalytics/README.md`, `VtuberFollowers/README.md`. Документация из вложенных каталогов (`Eye/database/`, `Eye/loader/`, `Eye/streams/`, `Eye/users/`, `Eye/viewers/`, `VtuberFollowers/data/`, `VtuberFollowers/Graphics/`, `VtuberFollowers/util/`) перенесена в README соответствующих родительских папок.

## Общие сведения о GraphQL API

Все компоненты используют один и тот же внутренний endpoint Twitch GraphQL:

- URL: `https://gql.twitch.tv/gql`
- `Client-ID`: `kd1unb4b3q4t58fwlpcbzcbnm76a8fp`
- Метод: `POST`, тело — JSON с полями `query` и `variables`
- В Go-сервисе `Eye` запрос отправляется с заголовком `Content-Type: text/plain;charset=UTF-8`, в Python-утилитах — через `requests.Session.post(..., json=...)`

API не является официальным публичным API Twitch, поэтому запросы могут ограничиваться (rate limit, блокировка chatters/followers API) и менять формат ответа. В сервисе `Eye` предусмотрены повторные попытки и обработка ошибок GraphQL (`errors`); в Python-утилитах также есть повторы запросов.

## Сервис `Eye` (Go)

Расположен в `Eye/`. Это многопоточный сборщик данных о стримах и их зрителях с сохранением в PostgreSQL и (задуманным) кэшированием пользователей в Redis.

Кратко:

- `main.go` запускает пулы горутин: 8 воркеров `streams` (`StreamsParseThreadPoolSize`) и 16 воркеров `users` (`UsersParseThreadPoolSize`).
- В бесконечном цикле каждые 10 минут: `streams.ForceLoad()` → сохранение `parse_data` и `stream_parse` → постановка стримов в очередь → для каждого чатера `viewers.ForceLoad()` → загрузка/чтение данных пользователя → сохранение `viewer_parse`.
- `streams.ForceLoad()` загружает активные стримы с языком `RU`, тегом `Vtuber`, сортировкой `RECENT`, по 30 на страницу.
- `viewers.ForceLoad()` загружает чатеров канала (`moderators`, `viewers`, `vips`), повторяя запросы при блокировке API.
- `users.ForceLoad()` загружает данные пользователя по логину (ID, логин, аватар, даты, описание, язык).
- `database.Saver` работает с PostgreSQL (`pgx/v5`) и Redis (`go-redis/v9`), операции записи защищены мьютексом.

Таблицы PostgreSQL:

- `parse_data (parse_id, time)` — запуск парсинга;
- `stream_parse (stream_parse_id, parse_id, stream_id, title, preview_image_url, viewers_count, broadcaster_id, broadcaster_login)` — стрим на момент парсинга;
- `viewer_parse (viewer_parse_id, stream_parse_id, user_id, login, profile_image_url, created_at, updated_at, deleted_at, description, language)` — зритель/чатер стрима.

Связи: `stream_parse.parse_id → parse_data.parse_id`, `viewer_parse.stream_parse_id → stream_parse.stream_parse_id`.

Запуск через Docker Compose (PostgreSQL 17, Redis, приложение):

```bash
cd Eye
docker compose up --build -d
```

Подробности, переменные окружения, описание всех пакетов и известные особенности — в [`Eye/README.md`](./Eye/README.md).

## Аналитика `EyeAnalytics`

Ноутбук `EyeAnalytics/main.ipynb` анализирует данные, собранные сервисом `Eye`:

1. Подключается к PostgreSQL через `psycopg2` (параметры подключения захардкожены в ноутбуке — замените на свои).
2. Выгружает таблицы `parse_data`, `stream_parse`, `viewer_parse`.
3. Строит для каждого стримера вектор посещаемости по уникальным `user_id` зрителей.
4. Понижает размерность (`sklearn.manifold.TSNE`, косинусная метрика) и кластеризует стримеров (`sklearn.cluster.HDBSCAN`).
5. Строит интерактивный scatter-график через `plotly.express`.

В первых ячейках приведены примеры SQL-запросов: посещения пользователя по стримерам, зрители стримера, список стримеров.

В папке сохраняются дампы базы данных `dumpfile-*` в разные моменты времени работы скрипта `Eye` на внешнем сервере. После дампа база данных полностью чистилась. Дампы очень большие (несколько гигабайт каждый) и игнорируются через `EyeAnalytics/.gitignore` (`dumpfile-*`).

Подробности — в [`EyeAnalytics/README.md`](./EyeAnalytics/README.md).

## Аналитика `VtuberFollowers`

Папка содержит анализ всех фолловеров всех рувитуберов.

- `vtube_analytics.ipynb` — основной ноутбук анализа аудитории;
- `data/` — списки витуберов и локальный кэш данных;
- `Graphics/` — сохранённые интерактивные HTML-графики;
- `util/` — Python-клиент Twitch GraphQL: фолловеры, подписки, данные пользователя, плюс тесты.

Критерии витуберов: face tracking модель (Live2D, VRoid и т.п.), стримы на Twitch, 1000+ фолловеров на Twitch.

Актуальный список хранится в `data/vtubers.txt` в формате `<twitch_id> # <login>`. Строки, начинающиеся с `#`, и пустые строки игнорируются. Старые версии: `data/vtubers_old.txt` (только логины) и `data/vtubers_old2.txt` (`id # login`).

Ноутбук анализирует рост аудитории, уникальных фолловеров, живую аудиторию, уникальность витуберов, локальные/глобальные подписки, кластеризацию (`TSNE`, `HDBSCAN`, `DBSCAN`), граф близости витуберов, а также сообщения чата/видео (кэш в `data/.temp/`).

Ноутбук импортирует локальный пакет `util` (`from util.followers import ...`) и читает `./data/vtubers.txt`, поэтому запускать его нужно из каталога `VtuberFollowers/`. Каталог `data/.temp/` — локальный кэш (CSV фолловеров, JSON сообщений/видео), полностью игнорируется `.gitignore` и может занимать десятки гигабайт.

Подробности по данным, утилитам, тестам и графикам — в [`VtuberFollowers/README.md`](./VtuberFollowers/README.md).

## Данные и кэши

- `VtuberFollowers/data/vtubers.txt` — основной список витуберов: `twitch_id # login` (строки-комментарии игнорируются);
- `VtuberFollowers/data/vtubers_old.txt`, `vtubers_old2.txt` — предыдущие версии списков (в `old` — логины, в `old2` — `id # login`);
- `VtuberFollowers/data/.temp/` — большой локальный кэш (CSV фолловеров, JSON сообщений/видео); не коммитится;
- `VtuberFollowers/Graphics/` — сохранённые HTML-графики;
- `EyeAnalytics/dumpfile-*` — дампы БД (игнорируются git).

## Требования и окружение

- Python 3.10+ (используются `dataclasses`, `typing`, `Optional`, f-строки; в локальном `.venv` проекта — Python 3.14);
- Python-пакеты для утилит и ноутбуков: `requests`, `pytest` (тесты); для ноутбуков — `numpy`, `pandas`, `matplotlib`, `plotly`, `scikit-learn`, `psycopg2`, `ipykernel` (а для отдельных ячеек анализа сообщений также `torch`, `transformers`);
- Go 1.25.5 (см. `Eye/go.mod`);
- PostgreSQL 17 и Redis для сервиса `Eye` (или Docker Compose);
- Docker и Docker Compose — опционально для запуска `Eye`.

## Известные особенности и несоответствия

- Сервис использует неофициальный GraphQL API Twitch с захардкоженным публичным `Client-ID`; возможны ограничения и блокировки.
- В `Eye/users/loader.go` объявлен `package streams` (не `users`). В `Eye/main.go` пакет импортируется с алиасом `users`, поэтому сборка работает, но имя пакета не совпадает с именем каталога.
- В `Eye/database/saver.go` определены константы `CreateQuery` (создание таблиц `parse_data`, `stream_parse`, `viewer_parse`) и `DeleteAllQuery` (удаление таблиц), но в текущем коде `NewSaver`/`main.go` они не выполняются — таблицы нужно создать вручную (например, выполнив SQL из `CreateQuery`).
- `Eye/main.go` при чтении пользователя вызывает `database.ReadUserData`, но `CacheUserData` в текущем коде не вызывается, поэтому кэш Redis фактически не заполняется, и данные пользователей загружаются из API повторно. Методы чтения и записи кэша при этом реализованы (TTL 24 часа).
- В `Eye/database_data.go` и `Eye/data.go` есть дублирующиеся структуры; фактически используются структуры из подпакетов (`database`, `streams`, `users`, `viewers`) и `Eye/data.go`.
- В Python-утилитах `followers` и `following` в текущей версии корректно разбирают `followers` и `follows` соответственно, однако соответствующие ендпойнты Twitch GraphQL могут быть заблокированы — `get_followers`/`get_following` после нескольких попыток возвращают `None`. `userdata` работает.
- В `VtuberFollowers/util/userdata.py` запрос назван `FOLLOWERS_REQUEST_BODY`, хотя фактически загружает данные пользователя; в `get_userdata_by_login` есть дублирующийся код разбора ответа. На поведение не влияет.
- Ноутбуки содержат исследовательский код с закомментированными путями и ручными настройками (имена стримеров, даты, пороги кластеризации, параметры подключения к БД); перед запуском их нужно адаптировать под свои данные.
- Большие каталоги данных (`.venv/`, `VtuberFollowers/data/.temp/`) не являются частью исходного кода и не должны документироваться/коммититься.

## Документация

- [`Eye/README.md`](./Eye/README.md) — сервис `Eye`, его пакеты (`database`, `loader`, `streams`, `users`, `viewers`), схема БД, запуск;
- [`EyeAnalytics/README.md`](./EyeAnalytics/README.md) — ноутбук анализа собранных данных и дампы БД;
- [`VtuberFollowers/README.md`](./VtuberFollowers/README.md) — данные витуберов, ноутбук, утилиты `util` и тесты, графики.

Документация намеренно хранится только в корневой папке и прямых подпапках репозитория; содержимое удалённых README из вложенных папок восстановлено в README их предковых каталогов (`Eye/README.md` и `VtuberFollowers/README.md`).
