# Twitch

Jupyter-ноутбуки с примерами аналитики Twitch на основе `util/`.

## Ноутбуки

- `followers_analytics.ipynb` — строит гистограмму дат подписок выбранного стримера. Использует `get_followers` из `util/followers.py`; перед запуском нужно добавить каталог `../util` в `sys.path` и указать `STREAMER_NAME`. Требуются пакеты `numpy`, `matplotlib`, `requests`.
- `userdata.ipynb` — исследование пользователей: бинарный поиск минимального и максимального ID аккаунтов и анализ подписок. Использует `get_userdata` из `util/userdata.py`.

## Зависимости

```bash
pip install numpy matplotlib requests jupyter
```

Ноутбуки содержат исследовательский код с ручными параметрами (имена, даты, выборки), которые нужно адаптировать под задачу.
