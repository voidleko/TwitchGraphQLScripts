# Twitch

Jupyter-ноутбуки с примерами аналитики Twitch на основе `Vtubers/util/`.

## Ноутбуки

- `followers_analytics.ipynb` — строит гистограмму дат подписок выбранного стримера. Использует `get_followers` из `Vtubers/util/followers.py`; перед запуском нужно добавить путь к `../Vtubers/util` в `sys.path` (в текущем ноутбуке указан старый путь `../util/`) и задать `STREAMER_NAME`. Требуются пакеты `numpy`, `matplotlib`, `requests`.
- `userdata.ipynb` — исследование пользователей: бинарный поиск минимального и максимального ID аккаунтов и анализ подписок. Использует `get_userdata` из `Vtubers/util/userdata.py` (нужно поправить путь импорта аналогично).

## Зависимости

```bash
pip install numpy matplotlib requests jupyter
```

Ноутбуки содержат исследовательский код с ручными параметрами (имена, даты, выборки), которые нужно адаптировать под задачу.
