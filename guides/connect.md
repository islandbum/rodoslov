# Подключение по MCP

Коннектор работает локально через стандартные потоки ввода и вывода (stdio). Он предоставляет инструкции и расчёты. Интернет-поиском и просмотром разрешённых вкладок занимается сам агент, если его среда это позволяет. Коннектор не получает паролей, не открывает браузер и не читает личные папки. Содержимое чата и параметры вызовов могут быть видны выбранному клиенту и провайдеру модели. Передавайте только обезличенные фрагменты.

## Установка

Скачайте проект и создайте рядом отдельное окружение Python 3.12. В macOS или Linux выполните команды ниже.

```sh
git clone https://github.com/islandbum/rodoslov && cd rodoslov
python3.12 -m venv ../rodoslov-env
../rodoslov-env/bin/python -m pip install --only-binary=:all: -r requirements.txt
../rodoslov-env/bin/python -c "import os,sys; print(sys.executable, os.path.abspath('connector.py'), sep=chr(10))"
```

В Windows PowerShell используйте следующие команды.

```powershell
git clone https://github.com/islandbum/rodoslov; cd rodoslov
py -3.12 -m venv ..\rodoslov-env
..\rodoslov-env\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
..\rodoslov-env\Scripts\python.exe -c "import os,sys; print(sys.executable, os.path.abspath('connector.py'), sep=chr(10))"
```

Первые две строки создают окружение и загружают пакеты. Последняя печатает два пути. В клиенте с поддержкой локального MCP добавьте сервер rodoslov. В command вставьте первый путь, в args вторую строку как один аргумент. Сохраните имеющиеся настройки. Пример для клиентов с разделом mcpServers приведён ниже. В JSON на Windows замените обратные косые черты на двойные.

```json
{
  "mcpServers": {
    "rodoslov": {
      "command": "/absolute/path/rodoslov-env/bin/python",
      "args": ["/absolute/path/rodoslov/connector.py"]
    }
  }
}
```

Для Claude Code и Codex достаточно одной команды из папки rodoslov (подставьте пути из вывода выше):

```sh
claude mcp add rodoslov -- /absolute/path/rodoslov-env/bin/python /absolute/path/rodoslov/connector.py
codex mcp add rodoslov -- /absolute/path/rodoslov-env/bin/python /absolute/path/rodoslov/connector.py
```

Справка: [Claude Code MCP](https://code.claude.com/docs/en/mcp), [Codex MCP](https://developers.openai.com/codex/mcp).

После подключения выберите подсказку rodoslov с параметром language (например, kk) или просто напишите агенту «запусти поиск». Подключение само по себе не отправляет сообщение.

| Инструмент | Входные данные | Результат |
|---|---|---|
| start_family | language, например uk | Приветствие и вопросы |
| archive_plan | place, year, event | Список кандидатов и что смотреть |
| age_to_birth | at в формате ГГГГ-ММ-ДД, age, unit равен months или years | Интервал рождения по полному возрасту |
| reading_check | volume по [формату карточки](tools.md) | Ошибки и задания на перечитывание |
| guide | section из skill, routes, field, tools, archives | Нужный раздел методики |

## Проверка на тестовом деле

```sh
../rodoslov-env/bin/python -m unittest discover -s tests -v
../rodoslov-env/bin/python rodoslov.py audit examples/demo.json
../rodoslov-env/bin/python rodoslov.py publish examples/demo.json ../first-edition --root p1 --lang ru
```

Ожидаются одна цель на перечитывание, один открытый вопрос и три связи разной силы. Команда publish пишет только в новую локальную папку. В Windows используйте Python из созданного окружения. Для обновления START.md и языковых страниц после изменения исходных текстов выполните `python3 pack.py`.
