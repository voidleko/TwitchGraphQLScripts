# util

Python-модули для работы с внутренним GraphQL API Twitch (`https://gql.twitch.tv/gql`). Расположены внутри `Vtubers/`, так как изначально использовались для аналитики витуберов, но подходят и для других задач.

## Состав

| Файл | Назначение | Статус |
| --- | --- | --- |
| `api.py` | Константы `API_URL`, `API_CLIENT_ID` | — |
| `data.py` | Датаклассы `UserData`, `FollowerData` и функции разбора JSON `json_to_user_data`, `json_to_follower_data` | — |
| `followers.py` | Загрузка всех фолловеров стримера (`get_followers`) | Не работает: ендпойнт заблокирован Twitch |
| `following.py` | Загрузка подписок пользователя (`get_following`) | Не работает: ендпойнт заблокирован Twitch |
| `userdata.py` | Загрузка данных пользователя по `login` или `id` (`get_userdata`, `get_userdata_by_login`) | Работает |

## Текущее состояние

На данный момент запросы `followers` и `following` не работают: соответствующие ендпойнты Twitch GraphQL заблокированы, поэтому `get_followers` и `get_following` после нескольких попыток возвращают `None`. Функционал `userdata` (`get_userdata` и `get_userdata_by_login`) сохранил работоспособность.

## Использование

Запускать скрипты из каталога `Vtubers/util/` (внутри используются абсолютные импорты `from data import ...`):

```bash
cd Vtubers/util

python3 followers.py <streamer>   # все фолловеры стримера
python3 following.py <user>       # все подписки пользователя
python3 userdata.py <login>       # данные пользователя
```

Из ноутбука `Vtubers/vtube_analytics.ipynb` модули импортируются как пакет `util.*` при запуске из каталога `Vtubers/`:

```python
from util.followers import get_followers
from util.userdata import get_userdata_by_login
```

Или из произвольного Python-кода, добавив `Vtubers/util` в `sys.path`:

```python
import sys
sys.path.insert(1, "./Vtubers/util")

from followers import get_followers
from following import get_following
from userdata import get_userdata_by_login

followers = get_followers("xkamysh", log=True)
following = get_following("nalek0", log=True)
user = get_userdata_by_login("xkamysh")
```

Все функции загрузки списков поддерживают повторные попытки: `repeat_times` (по умолчанию 5) и `repeat_delay` (по умолчанию 1.0 сек). При ошибке `get_followers`/`get_following` возвращают `None`.

## Тесты

Для всех модулей добавлены юнит-тесты в каталоге `tests/`. Большинство тестов не обращаются к реальному API: HTTP-сессия и `time.sleep` подменяются моками, проверяются разбор ответов, пагинация, повторные попытки и обработка ошибок. Исключение — `tests/test_userdata_real.py`: он проверяет `get_userdata` и `get_userdata_by_login` на реальном пользователе `nyamuras` (требуется доступ в сеть, работает только для `userdata`, так как остальные ендпойнты заблокированы).

Запуск из каталога `Vtubers/util/`:

```bash
python3 -m pytest tests
```

Или из корня репозитория:

```bash
python3 -m pytest Vtubers/util/tests
```

## Зависимости

- Python 3.10+
- `requests`
- `pytest` (для запуска тестов)
