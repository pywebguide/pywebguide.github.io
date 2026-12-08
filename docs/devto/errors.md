---
title: 6 Python errors every beginner hits (and how to read them)
published: false
description: TypeError, NameError, IndexError, KeyError, IndentationError and the sneaky .sort() bug, with real tracebacks and fixes.
tags: python, beginners, tutorial, debugging
cover_image: https://pywebguide.github.io/assets/og/en/debugging.png
---

When you start learning Python, the red text at the bottom of the screen is scary. It's actually the most useful thing Python gives you. Below are six errors that almost every beginner meets in their first week. Each comes with real output from Python 3.13 and the fix.

**How to read a traceback:** start from the **last line**. It tells you *what* went wrong. The lines above it tell you *where*: the file, the line number and the exact place, marked with `^^^`.

> I shortened the file paths to `.../main.py`. Everything else is exactly what Python printed.

## 1. `input()` always returns a string

```python
age = input("How old are you? ")
print("Next year you will be", age + 1)
```

```
How old are you? 17
Traceback (most recent call last):
  File ".../main.py", line 2, in <module>
    print("Next year you will be", age + 1)
                                   ~~~~^~~
TypeError: can only concatenate str (not "int") to str
```

You typed `17`, but `input()` gave you the text `"17"`. Python won't add a number to text, because it can't guess what you meant. Convert it yourself:

```python
age = int(input("How old are you? "))
print("Next year you will be", age + 1)
```

```
How old are you? 17
Next year you will be 18
```

## 2. A typo in a variable name

```python
name = "Aruzhan"
print("Hello,", nmae)
```

```
Traceback (most recent call last):
  File ".../main.py", line 2, in <module>
    print("Hello,", nmae)
                    ^^^^
NameError: name 'nmae' is not defined
```

`NameError` almost always means a typo, or a variable that you use before you create it. Python is case-sensitive too: `Name` and `name` are different variables.

## 3. `.sort()` returns nothing

This one has no error on the line with the bug:

```python
numbers = [3, 1, 2]
numbers = numbers.sort()
print(numbers[0])
```

```
Traceback (most recent call last):
  File ".../main.py", line 3, in <module>
    print(numbers[0])
          ~~~~~~~^^^
TypeError: 'NoneType' object is not subscriptable
```

`list.sort()` sorts the list **in place** and returns `None`. So line 2 replaced your list with `None`. When you see `'NoneType' object ...`, look for the line where the variable got its value. Fix:

```python
numbers = [3, 1, 2]
numbers.sort()
print(numbers[0])
```

```
1
```

(Or `numbers = sorted(numbers)`: `sorted()` returns a new list.)

## 4. Index out of range

```python
fruits = ["apple", "banana", "cherry"]
print(fruits[3])
```

```
Traceback (most recent call last):
  File ".../main.py", line 2, in <module>
    print(fruits[3])
          ~~~~~~^^^
IndexError: list index out of range
```

Counting starts at 0. Three items have indexes 0, 1 and 2. The last one is `fruits[2]`, or `fruits[-1]`.

## 5. A missing dictionary key

```python
prices = {"bread": 250, "milk": 480}
print(prices["Milk"])
```

```
Traceback (most recent call last):
  File ".../main.py", line 2, in <module>
    print(prices["Milk"])
          ~~~~~~^^^^^^^^
KeyError: 'Milk'
```

The key is `"milk"` with a small `m`. If a key might be missing, use `.get()` with a default value:

```python
prices = {"bread": 250, "milk": 480}
print(prices.get("Milk", "no such product"))
```

```
no such product
```

## 6. Indentation

```python
score = 7
if score > 5:
print("You passed")
```

```
  File ".../main.py", line 3
    print("You passed")
    ^^^^^
IndentationError: expected an indented block after 'if' statement on line 2
```

In Python, indentation is part of the syntax: it shows which lines belong to the `if`. Add 4 spaces before `print`. Note that there's no `Traceback` line here. Python found the problem before running anything, so **no** line of the program ran.

## The habit that helps most

Read the last line, find the line number, then look at the variables on that line and ask: "what is actually in this variable right now?" A quick `print(repr(x))` or `print(f"{x=}")` answers that faster than staring at the code.

---

I'm building a free beginner course where all these examples run right in the browser, with nothing to install: **[PyWeb Guide](https://pywebguide.github.io/en/)**. It covers lessons, 187 auto-checked exercises, and then your first site in Flask or Django and a Telegram bot. There's a whole page on [debugging and reading tracebacks](https://pywebguide.github.io/en/debugging.html). The course is in English, Russian and Kazakh.

Which error confused you the most when you started?
