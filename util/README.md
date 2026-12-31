# util

Python-модули для работы с внутренним GraphQL API Twitch (`https://gql.twitch.tv/gql`).

## Состав

| Файл | Назначение |
| --- | --- |
| `api.py` | Константы `API_URL`, `API_CLIENT_ID` |
| `data.py` | Датаклассы `UserData`, `FollowerData` и функции разбора JSON `json_to_user_data`, `json_to_follower_data` |
| `followers.py` | Загрузка всех фолловеров стримера (`get_followers`) |
| `following.py` | Загрузка подписок пользователя (`get_following`) |
| `userdata.py` | Загрузка данных пользователя по `login` или `id` (`get_userdata`, `get_userdata_by_login`) |

## Использование

Запускать скрипты из каталога `util/` (внутри используются абсолютные импорты `from data import ...`):

```bash
cd util

python3 followers.py <streamer>   # все фолловеры стримера
python3 following.py <user>       # все подписки пользователя
python3 userdata.py <login>       # данные пользователя
```

Или из Python-кода, добавив `util` в `sys.path`:

```python
import sys
sys.path.insert(1, "./util")

from followers import get_followers
from following import get_following
from userdata import get_userdata_by_login

followers = get_followers("xkamysh", log=True)
following = get_following("nalek0", log=True)
user = get_userdata_by_login("xkamysh")
```

Все функции загрузки списков поддерживают повторные попытки: `repeat_times` (по умолчанию 5) и `repeat_delay` (по умолчанию 1.0 сек). При ошибке `get_followers`/`get_following` возвращают `None`.

## Зависимости

- Python 3.10+
- `requests`

## Примечание

В `following.py` запрос содержит поле `follows`, но функция `get_following` читает из ответа ключ `followers` — при необходимости исправьте ключ на `follows`.
