# VtuberFollowers

Аналитика русскоязычного сообщества витуберов на Twitch.

> **Заметка автора:** папка с анализом всех фолловеров всех рувитуберов.

## Структура

- `vtube_analytics.ipynb` — основной ноутбук анализа аудитории;
- `data/` — списки витуберов и локальный кэш данных;
- `Graphics/` — сохранённые интерактивные HTML-графики;
- `util/` — Python-клиент Twitch GraphQL: фолловеры, подписки, данные пользователя, а также тесты.

## Критерии витуберов

- Face tracking модель (Live2D, VRoid и т.п.);
- Стримы на Twitch;
- 1000+ фолловеров на Twitch.

## Список витуберов и данные

Хранится в `data/vtubers.txt`. Формат строки:

```text
<twitch_id> # <login>
```

Строки, начинающиеся с `#`, и пустые строки игнорируются. Для каждого логина существует аккаунт `https://www.twitch.tv/{login}`.

Файлы в `data/`:

- `vtubers.txt` — актуальный список витуберов: `<twitch_id> # <login>`;
- `vtubers_old.txt` — старый список (только логины, строки-комментарии с `#` игнорируются);
- `vtubers_old2.txt` — промежуточный список в формате `<twitch_id> # <login>`;
- `.temp/` — локальный кэш загрузок (полностью игнорируется `data/.temp/.gitignore`):
  - `followers_<год>_<месяц>_<день>.csv` — кэш фолловеров витуберов;
  - `message/` — JSON-кэш сообщений чата;
  - `video/`, `videos/` — JSON-кэш метаданных видео.

Пример `vtubers.txt`:

```text
455187878 # nesaga_micune
1037094308 # fumm_y
```

Каталог `.temp` очень большой (может занимать десятки гигабайт); для анализа можно использовать уже существующие кэши или пересобрать их заново через ноутбук (режим `online=True`).

## Что анализируется в ноутбуке

Основной ноутбук `vtube_analytics.ipynb`:

- загрузка списка витуберов из `data/vtubers.txt` (формат: `id # login`, строки с `#` без ID игнорируются);
- загрузка фолловеров с кэшированием в CSV (`data/.temp/followers_<год>_<месяц>_<день>.csv`);
- графики роста аудитории и фолловеров по дням;
- уникальные фолловеры и живая аудитория;
- уникальность витуберов (доля фолловеров с 1, 2, 3, 4+ и 12+ локальными подписками);
- кластеризация витуберов по векторам фолловеров (`DBSCAN`, `HDBSCAN`, `TSNE`);
- локальные и глобальные подписки зрителей и их количество;
- граф близости витуберов (косинусное расстояние);
- загрузка метаданных сообщений/видео в `data/.temp/message`, `data/.temp/video`, `data/.temp/videos`;
- отдельные ячейки анализа сообщений (используют `torch`/`transformers`);
- сохранение интерактивных графиков в `Graphics/`.

## Запуск ноутбука

Ноутбук импортирует локальный пакет `util` (`from util.followers import ...`) и читает `./data/vtubers.txt`, поэтому запускать его нужно из каталога `VtuberFollowers/`:

```bash
cd VtuberFollowers
jupyter notebook vtube_analytics.ipynb
```

Основные зависимости: `numpy`, `pandas`, `matplotlib`, `plotly`, `scikit-learn`, `requests`, `jupyter` (для отдельных ячеек — `torch`, `transformers`). В ноутбуке выбор кэша и режим `online` задаются вручную (имена стримеров, даты и пороги кластеризации также правятся вручную).

## Python-утилиты (`util/`)

Модули для работы с внутренним GraphQL API Twitch (`https://gql.twitch.tv/gql`). Расположены внутри `VtuberFollowers/`, так как изначально использовались для аналитики витуберов, но подходят и для других задач.

### Состав

| Файл           | Назначение                                                                                                | Статус                                    |
| -------------- | --------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| `api.py`       | Константы `API_URL`, `API_CLIENT_ID`                                                                      | —                                         |
| `data.py`      | Датаклассы `UserData`, `FollowerData` и функции разбора JSON `json_to_user_data`, `json_to_follower_data` | —                                         |
| `followers.py` | Загрузка всех фолловеров стримера (`get_followers`)                                                       | Не работает: ендпойнт заблокирован Twitch |
| `following.py` | Загрузка подписок пользователя (`get_following`)                                                          | Не работает: ендпойнт заблокирован Twitch |
| `userdata.py`  | Загрузка данных пользователя по `login` или `id` (`get_userdata`, `get_userdata_by_login`)                | Работает                                  |

Константы подключения (`api.py`):

```python
API_URL = "https://gql.twitch.tv/gql"
API_CLIENT_ID = "kd1unb4b3q4t58fwlpcbzcbnm76a8fp"
```

Модели и функции (`data.py`):

- `UserData` — `id`, `login`, `created_at`, `deleted_at`, `follows_count`;
- `FollowerData` — `user: Optional[UserData]`, `followed_at: datetime`;
- `json_to_user_data(data)` — преобразование JSON-узла пользователя в `UserData`;
- `json_to_follower_data(data)` — преобразование ребра списка фолловеров/подписок в `FollowerData`.

### `followers.py` и `following.py`

`get_followers(streamer, log=False, repeat_times=5, repeat_delay=1.0)` и `get_following(user, log=False, repeat_times=5, repeat_delay=1.0)`:

- загружают список постранично (курсор `after`, по 100 записей на страницу);
- возвращают `List[FollowerData]` или `None` при ошибке загрузки;
- повторяют запрос до `repeat_times` раз с задержкой `repeat_delay` секунд;
- продолжают загрузку, пока `pageInfo.hasNextPage` истинно;
- `following.py` использует GraphQL-поле `follows` и разбирает `data['data']['user']['follows']` (актуальный код корректен; ранее в документации упоминалась ошибка с полем `followers`).

### `userdata.py`

- `get_userdata(id: int, log: bool = False) -> Optional[UserData]`;
- `get_userdata_by_login(login: str, log: bool = False) -> Optional[UserData]`.

Возвращают `None`, если пользователь не найден.

### Текущее состояние

На данный момент запросы `followers` и `following` не работают: соответствующие ендпойнты Twitch GraphQL заблокированы, поэтому `get_followers` и `get_following` после нескольких попыток возвращают `None`. Функционал `userdata` (`get_userdata` и `get_userdata_by_login`) сохранил работоспособность.

### Использование

Запускать скрипты из каталога `VtuberFollowers/util/` (внутри используются абсолютные импорты `from data import ...`):

```bash
cd VtuberFollowers/util

python3 followers.py <streamer>   # все фолловеры стримера
python3 following.py <user>       # все подписки пользователя
python3 userdata.py <login>       # данные пользователя
```

Из ноутбука `VtuberFollowers/vtube_analytics.ipynb` модули импортируются как пакет `util.*` при запуске из каталога `VtuberFollowers/`:

```python
from util.followers import get_followers
from util.userdata import get_userdata_by_login
```

Или из произвольного Python-кода, добавив `VtuberFollowers/util` в `sys.path`:

```python
import sys
sys.path.insert(1, "./VtuberFollowers/util")

from followers import get_followers
from following import get_following
from userdata import get_userdata_by_login

followers = get_followers("xkamysh", log=True)
user = get_userdata_by_login("xkamysh")
```

Все функции загрузки списков поддерживают повторные попытки: `repeat_times` (по умолчанию 5) и `repeat_delay` (по умолчанию 1.0 сек). При ошибке `get_followers`/`get_following` возвращают `None`.

### Тесты

Для всех модулей добавлены юнит-тесты в каталоге `VtuberFollowers/util/tests/`. Большинство тестов не обращаются к реальному API: HTTP-сессия и `time.sleep` подменяются моками, проверяются разбор ответов, пагинация, повторные попытки и обработка ошибок. Исключение — `tests/test_userdata_real.py`: он проверяет `get_userdata` и `get_userdata_by_login` на реальном пользователе `nyamuras` (требуется доступ в сеть, работает только для `userdata`, так как остальные ендпойнты заблокированы).

Запуск из каталога `VtuberFollowers/util/`:

```bash
python3 -m pytest tests
```

Или из корня репозитория:

```bash
python3 -m pytest VtuberFollowers/util/tests
```

Зависимости утилит: Python 3.10+, `requests`, `pytest` (для запуска тестов).

## Графики (`Graphics/`)

### Уникальность

#### Уникальность витуберов

[vtubers_uniqueness_1_2.html](Graphics/vtubers_uniqueness_1_2.html)

#### Доля фолловеров с 4+ локальными подписками

[vtubers_uniqueness_4_2000.html](Graphics/vtubers_uniqueness_4_2000.html)

#### Доля фолловеров с 7+ локальными подписками

[vtubers_uniqueness_7_2000.html](Graphics/vtubers_uniqueness_7_2000.html)

#### Доля фолловеров с 12+ локальными подписками

[vtubers_uniqueness_12_2000.html](Graphics/vtubers_uniqueness_12_2000.html)

#### Уникальность витуберов с подсвеченными кластерными уникалами

[vtuber_uniqueness_with_clustering_uniqueness.html](Graphics/vtuber_uniqueness_with_clustering_uniqueness.html)

### Кластеризация

#### Разделение витуберов на кластеры

##### Разрешая парные кластеры

[vtuber_clusterisation_HDBSCAN_2+.html](Graphics/vtuber_clusterisation_HDBSCAN_2+.html)

##### Запрещая парные кластеры

[vtuber_clusterisation_HDBSCAN_3+.html](Graphics/vtuber_clusterisation_HDBSCAN_3+.html)

#### DBSCAN

Несколько графиков с кластеризацией алгоритмом DBSCAN, чтобы посмотреть уникалов.

##### Eps = 0.8

[vtuber_clusterisation_DBSCAN_0.8_for_loop.html](Graphics/vtuber_clusterisation_DBSCAN_0.8_for_loop.html)

##### Eps = 0.82

[vtuber_clusterisation_DBSCAN_0.82_for_loop.html](Graphics/vtuber_clusterisation_DBSCAN_0.82_for_loop.html)

##### Eps = 0.84

[vtuber_clusterisation_DBSCAN_0.84_for_loop.html](Graphics/vtuber_clusterisation_DBSCAN_0.84_for_loop.html)

##### Eps = 0.86

[vtuber_clusterisation_DBSCAN_0.86_for_loop.html](Graphics/vtuber_clusterisation_DBSCAN_0.86_for_loop.html)

##### Eps = 0.88

[vtuber_clusterisation_DBSCAN_0.88_for_loop.html](Graphics/vtuber_clusterisation_DBSCAN_0.88_for_loop.html)

##### Eps = 0.9

[vtuber_clusterisation_DBSCAN_0.9_for_loop.html](Graphics/vtuber_clusterisation_DBSCAN_0.9_for_loop.html)

##### Eps = 0.92

По этому графику выделялись уникалы:

[vtuber_clusterisation_DBSCAN_0.92.html](Graphics/vtuber_clusterisation_DBSCAN_0.92.html)
