# Проверка страницы venv.html на Windows

Дата проверки: 04.12.2026. Команды со страницы [venv.html](../venv.html) выполнены на настоящем ноутбуке
с Windows; ниже приведён вывод без сокращений. Страница venv.html при этом не менялась.

## Система

| Что | Значение |
|---|---|
| Windows | Windows 11 Home Single Language, 26H2, сборка 26300.9974 (`[System.Environment]::OSVersion` → `Microsoft Windows NT 10.0.26300.0`; в реестре `ProductName` по-старому записано «Windows 10 Home Single Language») |
| `cmd /c ver` | `Microsoft Windows [Version 10.0.26300.9974]` |
| PowerShell | Windows PowerShell 5.1.26100.9818, запуск с `-NoProfile` |
| Python | 3.13.17 (python.org, `C:\Users\Admin\AppData\Local\Programs\Python\Python313`), команда `python` есть |
| pip | 26.2.2 (в новом окружении) |
| Язык системы | русский (заголовок `Каталог:` у `dir` по-русски, сообщение об ошибке PowerShell — на английском) |

Папка проекта — пустая временная папка `proj` (не внутри репозитория) с одним файлом `app.py`,
точно как на странице:

```python
import requests

request = requests.Request("GET", "https://api.example.com/search", params={"q": "python", "page": 2})
print(request.prepare().url)
print("requests", requests.__version__)
```

Полный путь к папке: `C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj`
(у читателя будет короче, например `C:\Users\Имя\proj`).

До проверки политика выполнения сценариев была по умолчанию: все области `Undefined`, действующая — `Restricted`.

## Команды и вывод (PowerShell)

### python --version

```
PS> python --version
Python 3.13.17
```

### python -m venv .venv; dir .venv

```
PS> python -m venv .venv
PS> dir .venv


    Каталог: C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\.venv


Mode                 LastWriteTime         Length Name
----                 -------------         ------ ----
d-----         12/4/2026   8:33 PM                Include
d-----         12/4/2026   8:33 PM                Lib
d-----         12/4/2026   8:33 PM                Scripts
-a----         12/4/2026   8:33 PM             71 .gitignore
-a----         12/4/2026   8:33 PM            363 pyvenv.cfg
```

`python -m venv .venv` ничего не печатает. Содержимое `.venv\Scripts`:

```
activate, activate.bat, activate.fish, Activate.ps1, deactivate.bat, pip.exe, pip3.13.exe, pip3.exe, python.exe, pythonw.exe
```

(после `pip install requests` там же появляются `idna.exe` и `normalizer.exe`.)

`.venv\pyvenv.cfg`:

```
home = C:\Users\Admin\AppData\Local\Programs\Python\Python313
include-system-site-packages = false
version = 3.13.17
executable = C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe
command = C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe -m venv C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\.venv
```

### python -c "import sys; print(sys.prefix)" — до включения

```
PS> python -c "import sys; print(sys.prefix)"
C:\Users\Admin\AppData\Local\Programs\Python\Python313
```

### .venv\Scripts\activate — первая попытка

```
PS> .venv\Scripts\activate
.venv\Scripts\activate : File
C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\.venv\Scripts\Activate.ps1 cannot be loaded
because running scripts is disabled on this system. For more information, see about_Execution_Policies at
https:/go.microsoft.com/fwlink/?LinkID=135170.
At line:1 char:1
+ .venv\Scripts\activate
+ ~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : SecurityError: (:) [], PSSecurityException
    + FullyQualifiedErrorId : UnauthorizedAccess
```

### Set-ExecutionPolicy -Scope CurrentUser RemoteSigned и повтор

```
PS> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
PS> Get-ExecutionPolicy -List

        Scope ExecutionPolicy
        ----- ---------------
MachinePolicy       Undefined
   UserPolicy       Undefined
      Process       Undefined
  CurrentUser    RemoteSigned
 LocalMachine       Undefined

PS> .venv\Scripts\activate
(.venv) PS C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj>
```

`Set-ExecutionPolicy` ничего не напечатал и не спросил подтверждения (запуск без интерактивной консоли).
Активация прошла без вывода; `Activate.ps1` выводит приписку `(.venv) ` зелёным перед строкой приглашения,
`$env:VIRTUAL_ENV` = `C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\.venv`.

### python -c "import sys; print(sys.prefix)"; pip list — после включения

```
(.venv) PS> python -c "import sys; print(sys.prefix)"
C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\.venv
(.venv) PS> pip --version
pip 26.2.2 from C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\.venv\Lib\site-packages\pip (python 3.13)
(.venv) PS> pip list
Package Version
------- -------
pip     26.2.2
```

### python app.py; pip install requests; python app.py

```
(.venv) PS> python app.py
Traceback (most recent call last):
  File "C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\app.py", line 1, in <module>
    import requests
ModuleNotFoundError: No module named 'requests'
(.venv) PS> pip install requests
Collecting requests
  Using cached requests-2.34.2-py3-none-any.whl.metadata (4.8 kB)
Collecting charset_normalizer<4,>=2 (from requests)
  Using cached charset_normalizer-3.5.3-cp313-cp313-win_amd64.whl.metadata (44 kB)
Collecting idna<4,>=2.5 (from requests)
  Using cached idna-3.21-py3-none-any.whl.metadata (7.2 kB)
Collecting urllib3<3,>=1.26 (from requests)
  Using cached urllib3-2.8.0-py3-none-any.whl.metadata (7.4 kB)
Collecting certifi>=2023.5.7 (from requests)
  Using cached certifi-2026.11.20-py3-none-any.whl.metadata (2.5 kB)
Using cached requests-2.34.2-py3-none-any.whl (73 kB)
Using cached charset_normalizer-3.5.3-cp313-cp313-win_amd64.whl (213 kB)
Using cached idna-3.21-py3-none-any.whl (69 kB)
Using cached urllib3-2.8.0-py3-none-any.whl (135 kB)
Using cached certifi-2026.11.20-py3-none-any.whl (127 kB)
Installing collected packages: urllib3, idna, charset_normalizer, certifi, requests

Successfully installed certifi-2026.11.20 charset_normalizer-3.5.3 idna-3.21 requests-2.34.2 urllib3-2.8.0

[notice] A new release of pip is available: 26.2.2 -> 26.3
[notice] To update, run: python.exe -m pip install --upgrade pip
(.venv) PS> python app.py
https://api.example.com/search?q=python&page=2
requests 2.34.2
```

`Using cached` — пакеты уже были в кэше pip на этом компьютере (ставились раньше). При первой установке
вместо этого будет `Downloading`, как на странице.

Дополнительно `pip show requests`:

```
(.venv) PS> pip show requests
Name: requests
Version: 2.34.2
Summary: Python HTTP for Humans.
Home-page:
Author:
Author-email: Kenneth Reitz <me@kennethreitz.org>
License: Apache-2.0
Location: C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\.venv\Lib\site-packages
Requires: certifi, charset_normalizer, idna, urllib3
Required-by:
```

### pip freeze > requirements.txt; type requirements.txt

```
(.venv) PS> pip freeze > requirements.txt
(.venv) PS> type requirements.txt
certifi==2026.11.20
charset-normalizer==3.5.3
idna==3.21
requests==2.34.2
urllib3==2.8.0
```

Первые байты файла: `255 254 99 0` (`FF FE` — метка UTF-16 LE). В Windows PowerShell 5.1 оператор `>`
пишет файл в UTF-16, а не в UTF-8. pip такой файл читает:

```
(.venv) PS> pip install -r requirements.txt
Requirement already satisfied: certifi==2026.11.20 in .\.venv\Lib\site-packages (from -r requirements.txt (line 1)) (2026.11.20)
Requirement already satisfied: charset-normalizer==3.5.3 in .\.venv\Lib\site-packages (from -r requirements.txt (line 2)) (3.5.3)
Requirement already satisfied: idna==3.21 in .\.venv\Lib\site-packages (from -r requirements.txt (line 3)) (3.21)
Requirement already satisfied: requests==2.34.2 in .\.venv\Lib\site-packages (from -r requirements.txt (line 4)) (2.34.2)
Requirement already satisfied: urllib3==2.8.0 in .\.venv\Lib\site-packages (from -r requirements.txt (line 5)) (2.8.0)
```

### deactivate

```
(.venv) PS> deactivate
PS> python -c "import sys; print(sys.prefix)"
C:\Users\Admin\AppData\Local\Programs\Python\Python313
```

`deactivate` ничего не печатает, приписка `(.venv)` пропадает.

## То же включение в cmd

```
PS> cmd /c ".venv\Scripts\activate.bat && python -c ""import sys; print(sys.prefix)"""
C:\Users\Admin\AppData\Local\Temp\claude\s\003116450482\scratchpad\proj\.venv
```

В cmd политика выполнения PowerShell не действует: `activate.bat` работает и до `Set-ExecutionPolicy`.

## Чем Windows отличается от страницы venv.html

1. **Папки окружения.** Вместо `bin include lib lib64 pyvenv.cfg` — `Include`, `Lib`, `Scripts`, `pyvenv.cfg`
   (с большой буквы); `lib64` нет. `dir` в PowerShell показывает и `.gitignore`, который `ls` на Linux
   скрывает как файл с точкой.
2. **Пакеты лежат в `.venv\Lib\site-packages`**, без папки `python3.13` (на Linux — `.venv/lib/python3.13/site-packages`).
   Это видно в `Location:` у `pip show` и в `pip --version`.
3. **Включение — `.venv\Scripts\activate`** (обратная косая черта, без `source`). В `Scripts` лежат
   `Activate.ps1` для PowerShell и `activate.bat` для cmd; команды — `python.exe`, `pip.exe`.
4. **В PowerShell первое включение падает** на свежей Windows: действующая политика `Restricted`,
   ошибка `...Activate.ps1 cannot be loaded because running scripts is disabled on this system`
   (`PSSecurityException`, `UnauthorizedAccess`). На русской Windows текст ошибки здесь был на английском.
   Помогает `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (один раз, без прав администратора).
   В cmd этой ошибки нет.
5. **Пути.** `sys.prefix` до включения — `C:\Users\<имя>\AppData\Local\Programs\Python\Python313`
   (на странице `/usr/local`), после — `C:\...\proj\.venv`. Traceback показывает путь с `C:\` и `\`.
6. **Команда `python` работает и вне окружения.** На этом компьютере есть и `python3`
   (`Python313\python3.exe`, плюс заглушка Microsoft Store в `WindowsApps`), но в `.venv\Scripts` есть только `python.exe`.
7. **Колёса пакетов** с кодом на C — `win_amd64` (`charset_normalizer-3.5.3-cp313-cp313-win_amd64.whl`,
   213 kB) вместо `manylinux…x86_64` (256 kB).
8. **Совет pip об обновлении** другой: `To update, run: python.exe -m pip install --upgrade pip`
   (на странице `pip install --upgrade pip`). При запуске `.venv\Scripts\pip` без включения окружения
   pip пишет полный путь к `python.exe` окружения.
9. **`pip freeze > requirements.txt` в Windows PowerShell 5.1 создаёт файл в UTF-16 LE** (байты `FF FE`).
   `type` и `pip install -r` его читают, но в редакторе или в Git он может выглядеть как двоичный.
   В cmd и в PowerShell 7 `>` пишет обычный текст; в 5.1 можно `pip freeze | Out-File -Encoding utf8 requirements.txt`.
10. **Вывод `dir`** в PowerShell — таблица `Mode / LastWriteTime / Length / Name` с заголовком `Каталог:`
    вместо короткого списка `ls`.
11. **Совпадает со страницей:** `pip list` в новом окружении (только `pip 26.2.2`), текст `ModuleNotFoundError`,
    версии пакетов (requests 2.34.2, certifi 2026.11.20, charset-normalizer 3.5.3, idna 3.21, urllib3 2.8.0),
    вывод `app.py` и `pip freeze`, работа `deactivate`.
