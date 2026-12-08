"""Короткое содержание уроков курса Python Fundamentals.

Тексты намеренно небольшие: один экран — одна мысль. Полные формулировки
и методические комментарии — в docs/05-demo-course.md.
"""


def text(value: str) -> dict:
    return {"type": "text", "payload": {"text": value}}


def code(value: str, output: str = "", runnable: bool = True, stdin: list[str] | None = None) -> dict:
    return {
        "type": "code_example",
        "payload": {
            "language": "python",
            "code": value,
            "output": output,
            "runnable": runnable,
            "stdin": stdin,
        },
    }


def callout(title: str, value: str, variant: str = "info") -> dict:
    return {"type": "callout", "payload": {"title": title, "text": value, "variant": variant}}


def summary(items: list[str]) -> dict:
    return {"type": "summary", "payload": {"items": items}}


def exercise(key: str) -> dict:
    return {"type": "exercise", "payload": {"exercise_key": key}}


def choice(key: str, prompt: str, options: list[tuple[str, str]], correct: str, hints: list[str], difficulty: int = 1) -> dict:
    return {
        "stable_key": key,
        "type": "single_choice",
        "prompt": {"text": prompt},
        "payload": {"options": [{"key": k, "text": v} for k, v in options]},
        "solution": {"correct_key": correct},
        "grading": {"strategy": "exact"},
        "difficulty": difficulty,
        "xp_base": 5,
        "verification": "server",
        "hints": hints,
    }


def predict(key: str, prompt: str, source: str, expected: str, hints: list[str], difficulty: int = 1) -> dict:
    return {
        "stable_key": key,
        "type": "predict_output",
        "prompt": {"text": prompt},
        "payload": {"code": source, "language": "python", "input_mode": "text"},
        "solution": {"expected": expected},
        "grading": {"strategy": "normalized_text"},
        "difficulty": difficulty,
        "xp_base": 5,
        "verification": "server",
        "hints": hints,
    }


def fill(key: str, prompt: str, template: str, options: list[str], correct: str, hints: list[str]) -> dict:
    return {
        "stable_key": key,
        "type": "fill_blanks",
        "prompt": {"text": prompt},
        "payload": {
            "template": template,
            "language": "python",
            "blanks": [{"key": "value", "kind": "select", "options": options}],
        },
        "solution": {"value": correct},
        "grading": {"strategy": "exact"},
        "difficulty": 1,
        "xp_base": 5,
        "verification": "server",
        "hints": hints,
    }


def find(key: str, prompt: str, source: str, line: int, explanation: str, hints: list[str]) -> dict:
    return {
        "stable_key": key,
        "type": "find_error",
        "prompt": {"text": prompt},
        "payload": {"code": source, "language": "python", "selection": "line"},
        "solution": {"line": line, "explanation": explanation},
        "grading": {"strategy": "line"},
        "difficulty": 2,
        "xp_base": 10,
        "verification": "server",
        "hints": hints,
    }



def order(key: str, prompt: str, lines: list[tuple[str, str]], correct: list[str], hints: list[str]) -> dict:
    return {
        "stable_key": key,
        "type": "order_lines",
        "prompt": {"text": prompt},
        "payload": {"lines": [{"key": line_key, "text": text} for line_key, text in lines]},
        "solution": {"order": correct},
        "grading": {"strategy": "order"},
        "difficulty": 2,
        "xp_base": 10,
        "verification": "server",
        "hints": hints,
    }

def code_task(key: str, prompt: str, instructions: str, starter: str, expected: str, reference: str, hints: list[str], stdin: list[str] | None = None, patterns: list[str] | None = None) -> dict:
    return {
        "stable_key": key,
        "type": "code",
        "prompt": {"text": prompt},
        "payload": {
            "language": "python",
            "instructions": instructions,
            "starter_code": starter,
            "stdin": stdin,
        },
        "solution": {"expected_output": expected, "reference": reference, "patterns": patterns or []},
        "grading": {"strategy": "client_output"},
        "difficulty": 3,
        "xp_base": 15,
        "verification": "client",
        "hints": hints,
    }


LESSON_CONTENT: dict[str, dict] = {
    # ------------------------------------------------------------------ M1
    "lsn_what_is_python": {
        "blocks": [
            text("Программа — это последовательность инструкций. Python выполняет их сверху вниз, одну за другой."),
            callout("Интерпретатор", "Python не превращает код в отдельный .exe. Интерпретатор читает инструкции и сразу выполняет их."),
            code('print("Привет, мир!")', "Привет, мир!"),
            exercise("ex_what_is_python_1"),
        ],
        "exercises": [
            choice(
                "ex_what_is_python_1",
                "Что делает интерпретатор Python?",
                [("a", "Читает код и выполняет инструкции"), ("b", "Создаёт .exe"), ("c", "Проверяет орфографию")],
                "a",
                ["Вспомни, что происходит после запуска.", "Python не создаёт .exe автоматически.", "Интерпретатор выполняет код по шагам."],
            )
        ],
    },
    "lsn_first_program": {
        "blocks": [
            text("Первая программа — одна строка. Текст в кавычках называется строкой."),
            code('print("Привет, мир!")', "Привет, мир!"),
            callout("Кавычки", "Кавычки — часть кода. В выводе их не видно.", "warning"),
            exercise("ex_first_program_1"),
            exercise("ex_first_program_2"),
        ],
        "exercises": [
            predict("ex_first_program_1", "Что выведет программа?", 'print("Python")', "Python", ["Посмотри, что в кавычках.", "Кавычки не выводятся.", "Выведется слово Python."]),
            fill(
                "ex_first_program_2",
                "Добавь кавычки, чтобы программа вывела Привет.",
                'print(___)',
                ['"Привет"', "Привет", "print"],
                '"Привет"',
                ["Текст в Python заключается в кавычки.", "Без кавычек Python ищет переменную.", "Нужны двойные кавычки."],
            ),
        ],
    },
    "lsn_print": {
        "blocks": [
            text("print может выводить несколько значений. По умолчанию он разделяет их пробелом."),
            code('print("a", "b")', "a b"),
            text("Параметр sep меняет разделитель, а end — то, что печатается после строки."),
            code('print("a", "b", sep="-")', "a-b"),
            exercise("ex_print_1"),
        ],
        "exercises": [
            predict("ex_print_1", "Что выведет программа?", 'print("a", "b", sep="-")', "a-b", ["Обрати внимание на sep.", "sep задаёт разделитель.", "Разделитель — дефис."]),
        ],
    },
    "lsn_input": {
        "blocks": [
            text("input() показывает подсказку и ждёт ввода. Результат всегда строка."),
            code('name = input("Как тебя зовут? ")\nprint("Привет,", name)', "Как тебя зовут? Аня\nПривет, Аня", stdin=["Аня"]),
            callout("Важно", "Даже если ввести 18, input вернёт строку \"18\", а не число.", "warning"),
            exercise("ex_input_1"),
            exercise("ex_input_2"),
        ],
        "exercises": [
            choice("ex_input_1", "Какой тип имеет результат input()?", [("a", "str"), ("b", "int"), ("c", "float")], "a", ["Даже число вводится как текст.", "input возвращает строку.", "Для числа нужно int(input(...))."]),
            code_task(
                "ex_input_2",
                "Напиши программу, которая спрашивает имя и выводит приветствие.",
                "Используй input() и print(). Формат: Привет, <имя>!",
                'name = input("Как тебя зовут? ")\nprint("Привет, " + name + "!")',
                "Привет, Аня!",
                'name = input("Как тебя зовут? ")\nprint(f"Привет, {name}!")',
                ["Сначала получи имя через input().", "Соедини строку и имя.", "Не забудь восклицательный знак."],
                stdin=["Аня"],
                patterns=[r"^Привет, .+!$"],
            ),
        ],
    },
    # ------------------------------------------------------------------ M2
    "lsn_variables": {
        "blocks": [
            text("Переменная — это имя, под которым программа хранит значение. Ты придумываешь имя, а Python запоминает, что за ним стоит."),
            text("Знак = означает «положить значение в переменную», а не «равно». В математике = сравнивает, в Python — присваивает."),
            callout("Строка или число?", "В кавычках — строка, даже если внутри цифры. Без кавычек — число.", "info"),
            code('name = "Alex"\nage = 18\n\nprint(name)\nprint(age)\nprint("Возраст:", age)', "Alex\n18\nВозраст: 18"),
            code("score = 10\nscore = 20\nprint(score)", "20"),
            exercise("ex_variables_1"),
            exercise("ex_variables_2"),
            exercise("ex_variables_order_1"),
            exercise("ex_variables_3"),
            exercise("ex_variables_4"),
        ],
        "exercises": [
            predict("ex_variables_1", "Что выведет программа?", "x = 10\ny = 5\nprint(x + y)", "15", ["Посмотри значения x и y.", "+ между числами складывает.", "10 + 5 — одно число."], difficulty=1),
            fill("ex_variables_2", "Заполни пропуск, чтобы вышло Alex 18.", "name = ___\nage = 18\nprint(name, age)", ['"Alex"', "Alex", "18", '"18"'], '"Alex"', ["Строка в кавычках.", "Без кавычек это имя переменной.", "Нужно значение в двойных кавычках."]),
            order(
                "ex_variables_order_1",
                "Собери программу: создай name и age, затем выведи их.",
                [
                    ("l2", "age = 18"),
                    ("l1", "name = \"Alex\""),
                    ("l3", "print(name, age)"),
                ],
                ["l1", "l2", "l3"],
                ["Сначала создаётся name.", "age идёт после name.", "print — последним."],
            ),
            find("ex_variables_3", "Найди строку с ошибкой.", "name = Alex\nprint(name)", 1, "Alex без кавычек — это имя переменной, а не строка.", ["Ошибка в первой строке.", "Alex — текст.", "Тексту нужны кавычки."]),
            code_task(
                "ex_variables_4",
                "Создай переменные name и age и выведи две строки.",
                "name — строка, age — целое число. Выведи: «Меня зовут <имя>» и «Мне <возраст> лет».",
                '# Создай переменные\nname = ...\nage = ...\n\n# Выведи две строки\n',
                "Меня зовут Аня\nМне 18 лет",
                'name = "Аня"\nage = 18\nprint("Меня зовут", name)\nprint("Мне", age, "лет")',
                ["Сначала создай переменные.", "name — строка, age — число.", "print принимает несколько аргументов."],
                patterns=[r"^Меня зовут .+$", r"^Мне \d+ лет$"],
            ),
        ],
    },
    "lsn_numbers": {
        "blocks": [
            text("В Python есть целые числа (int) и дробные (float). Арифметика работает как в математике, но есть особенности."),
            code("print(7 + 2)\nprint(7 // 2)\nprint(7 % 2)\nprint(2 ** 3)", "9\n3\n1\n8"),
            callout("// и %", "// — целочисленное деление, % — остаток. 7 // 2 = 3, 7 % 2 = 1.", "info"),
            exercise("ex_numbers_1"),
            exercise("ex_numbers_2"),
        ],
        "exercises": [
            predict("ex_numbers_1", "Что выведет программа?", "print(7 // 2)", "3", ["// отбрасывает дробную часть.", "7 / 2 = 3.5.", "Целая часть — 3."]),
            fill("ex_numbers_2", "Вставь оператор остатка.", "print(7 ___ 2)", ["//", "%", "**"], "%", ["Остаток от деления.", "Это не деление.", "Оператор %."]),
        ],
    },
    "lsn_strings": {
        "blocks": [
            text("Строка — последовательность символов в кавычках. Строки можно соединять оператором +."),
            code('greeting = "Привет, " + "Аня"\nprint(greeting)\nprint(len(greeting))', "Привет, Аня\n11"),
            callout("Число и строка", '"10" + "5" даёт "105", а 10 + 5 — 15.', "warning"),
            exercise("ex_strings_1"),
            exercise("ex_strings_2"),
        ],
        "exercises": [
            predict("ex_strings_1", "Что выведет программа?", 'print("3" + "4")', "34", ["Оба значения — строки.", "+ склеивает строки.", "Получится 34, а не 7."]),
            find("ex_strings_2", "Найди строку с ошибкой.", 'age = "18"\nprint(age + 1)', 2, "Строку и число нельзя сложить без int().", ["Посмотри на строку 2.", "age — строка.", "Нужно int(age) + 1."]),
        ],
    },
    "lsn_booleans": {
        "blocks": [
            text("Булевы значения — это True и False. Они получаются из сравнений и условий."),
            code("print(10 > 3)\nprint(5 == 5)\nprint(5 != 5)", "True\nTrue\nFalse"),
            exercise("ex_booleans_1"),
            exercise("ex_booleans_2"),
        ],
        "exercises": [
            predict("ex_booleans_1", "Что выведет программа?", "print(10 > 3)", "True", ["10 больше 3?", "Результат сравнения — bool.", "Будет True."]),
            choice("ex_booleans_2", "Какое значение получится: 5 != 5?", [("a", "True"), ("b", "False")], "b", ["!= означает «не равно».", "5 равно 5.", "Значит, утверждение ложно."]),
        ],
    },
    "lsn_conversion": {
        "blocks": [
            text("input() возвращает строку. Чтобы считать число, нужно преобразовать тип."),
            code('age = int(input("Возраст: "))\nprint(age + 1)', "Возраст: 18\n19"),
            callout("Ошибка ValueError", 'int("10.5") не сработает: это не целое число. Нужен float().', "warning"),
            exercise("ex_conversion_1"),
            exercise("ex_conversion_2"),
        ],
        "exercises": [
            predict("ex_conversion_1", "Что выведет программа?", 'print(int("10") + 5)', "15", ["int превращает строку в число.", "10 + 5 = 15.", "Будет число 15."]),
            find("ex_conversion_2", "Найди строку с ошибкой.", 'age = input("Возраст: ")\nprint(age + 1)', 2, "input вернул строку, её нельзя сложить с числом.", ["input возвращает str.", "Нужно int(age).", "Ошибка во второй строке."]),
        ],
    },
    # ------------------------------------------------------------------ M3
    "lsn_comparison": {
        "blocks": [
            text("Операторы сравнения возвращают True или False: ==, !=, >, <, >=, <=."),
            code("print(5 == 5)\nprint(5 != 5)\nprint(5 >= 5)", "True\nFalse\nTrue"),
            exercise("ex_comparison_1"),
            exercise("ex_comparison_2"),
        ],
        "exercises": [
            predict("ex_comparison_1", "Что выведет программа?", "print(5 == 5)", "True", ["== проверяет равенство.", "5 равно 5.", "Результат True."]),
            fill("ex_comparison_2", "Вставь оператор «не равно».", "print(5 ___ 5)", ["==", "!=", ">="], "!=", ["Нужно проверить различие.", "Это !=.", "Результат будет False."]),
        ],
    },
    "lsn_logical": {
        "blocks": [
            text("and требует, чтобы оба условия были истинны. or — хотя бы одно. not переворачивает значение."),
            code("print(True and False)\nprint(True or False)\nprint(not True)", "False\nTrue\nFalse"),
            exercise("ex_logical_1"),
            exercise("ex_logical_2"),
        ],
        "exercises": [
            predict("ex_logical_1", "Что выведет программа?", "print(True and False)", "False", ["and требует оба True.", "Одно из значений False.", "Результат False."]),
            choice("ex_logical_2", "Какое условие истинно, если age = 20?", [("a", "age > 18 and age < 65"), ("b", "age < 18 or age > 65"), ("c", "not age > 18")], "a", ["Проверь каждое условие.", "20 больше 18 и меньше 65.", "Подходит первый вариант."]),
        ],
    },
    "lsn_if": {
        "blocks": [
            text("if выполняет блок кода, только если условие истинно. После условия нужно двоеточие, тело — с отступом."),
            code('age = 18\nif age >= 18:\n    print("Доступ разрешён")', "Доступ разрешён"),
            callout("Отступ", "Тело if выделяется четырьмя пробелами. Без отступа программа не запустится.", "warning"),
            exercise("ex_if_1"),
            exercise("ex_if_2"),
        ],
        "exercises": [
            predict("ex_if_1", "Что выведет программа?", 'age = 16\nif age >= 18:\n    print("OK")\nprint("Проверка завершена")', "Проверка завершена", ["Условие 16 >= 18 ложно.", "Тело if не выполнится.", "Но print после if выполнится."]),
            fill("ex_if_2", "Добавь двоеточие.", "if age >= 18___\n    print(\"OK\")", [":", ";", "->"], ":", ["После условия ставится двоеточие.", "Это часть синтаксиса.", "Нужен символ :."]),
        ],
    },
    "lsn_elif": {
        "blocks": [
            text("elif проверяется, только если предыдущие условия ложны. Ветви идут по порядку."),
            code('score = 75\nif score >= 90:\n    print("5")\nelif score >= 70:\n    print("4")\nelse:\n    print("3")', "4"),
            exercise("ex_elif_1"),
            exercise("ex_elif_2"),
        ],
        "exercises": [
            predict("ex_elif_1", "Что выведет программа?", 'score = 75\nif score >= 90:\n    print("5")\nelif score >= 70:\n    print("4")\nelse:\n    print("3")', "4", ["90 не выполнено.", "75 >= 70 — истинно.", "Сработает ветка elif."]),
            choice("ex_elif_2", "Сколько веток выполнится, если несколько условий истинны?", [("a", "Все"), ("b", "Только первая истинная"), ("c", "Ни одна")], "b", ["elif — это «иначе если».", "Проверка идёт сверху вниз.", "Сработает первая подходящая ветка."]),
        ],
    },
    "lsn_else": {
        "blocks": [
            text("else выполняется, если все предыдущие условия ложны. У else нет собственного условия."),
            code("n = 7\nif n % 2 == 0:\n    print(\"чётное\")\nelse:\n    print(\"нечётное\")", "нечётное"),
            exercise("ex_else_1"),
            exercise("ex_else_2"),
        ],
        "exercises": [
            predict("ex_else_1", "Что выведет программа?", "n = 4\nif n % 2 == 0:\n    print(\"чётное\")\nelse:\n    print(\"нечётное\")", "чётное", ["4 % 2 равно 0.", "Условие истинно.", "Сработает ветка if."]),
            find("ex_else_2", "Найди строку с ошибкой.", "if age >= 18:\nprint(\"OK\")\nelse:\n    print(\"Нет\")", 2, "Тело if должно быть с отступом.", ["Посмотри на print после if.", "Нет отступа.", "Добавь 4 пробела."]),
        ],
    },
    # ------------------------------------------------------------------ M4
    "lsn_while": {
        "blocks": [
            text("while повторяет блок, пока условие истинно. Внутри нужно менять переменную, иначе цикл не закончится."),
            code("count = 1\nwhile count <= 3:\n    print(count)\n    count = count + 1", "1\n2\n3"),
            callout("Бесконечный цикл", "Если забыть count = count + 1, условие всегда будет истинным.", "warning"),
            exercise("ex_while_1"),
            exercise("ex_while_2"),
        ],
        "exercises": [
            predict("ex_while_1", "Что выведет программа?", "count = 1\nwhile count <= 2:\n    print(count)\n    count += 1", "1\n2", ["Цикл идёт, пока count <= 2.", "Сначала 1, потом 2.", "После 3 условие ложно."]),
            find("ex_while_2", "Найди строку, после которой не хватает изменения счётчика.", "count = 1\nwhile count <= 3:\n    print(count)", 3, "После print не меняется count, поэтому условие всегда истинно.", ["Условие всегда истинно.", "Нет изменения счётчика.", "Нужно count += 1."]),
        ],
    },
    "lsn_for": {
        "blocks": [
            text("for проходит по последовательности и на каждом шаге берёт следующее значение."),
            code('for letter in "abc":\n    print(letter)', "a\nb\nc"),
            exercise("ex_for_1"),
            exercise("ex_for_2"),
        ],
        "exercises": [
            predict("ex_for_1", "Что выведет программа?", 'for x in "ab":\n    print(x)', "a\nb", ["Строка — последовательность символов.", "На каждом шаге один символ.", "Будут a и b."]),
            fill("ex_for_2", "Вставь ключевое слово цикла.", "___ x in range(3):\n    print(x)", ["for", "while", "if"], "for", ["Нужен цикл по последовательности.", "Это for.", "range(3) — последовательность."]),
        ],
    },
    "lsn_range": {
        "blocks": [
            text("range создаёт последовательность чисел. Правая граница не включается."),
            code("for i in range(1, 5):\n    print(i)", "1\n2\n3\n4"),
            callout("Запомнить", "range(1, 5) — это 1, 2, 3, 4. Пятёрки нет.", "info"),
            exercise("ex_range_1"),
            exercise("ex_range_2"),
        ],
        "exercises": [
            predict("ex_range_1", "Что выведет программа?", "for i in range(3):\n    print(i)", "0\n1\n2", ["range(3) начинается с 0.", "Правая граница не включается.", "Будут 0, 1, 2."]),
            fill("ex_range_2", "Сделай диапазон 1..5 включительно.", "for i in range(1, ___):\n    print(i)", ["5", "6", "7"], "6", ["Правая граница не включается.", "Чтобы включить 5, нужно 6.", "range(1, 6)."]),
        ],
    },
    "lsn_break": {
        "blocks": [
            text("break немедленно прерывает цикл. Часто используется при поиске."),
            code("for n in range(1, 10):\n    if n == 3:\n        break\n    print(n)", "1\n2"),
            exercise("ex_break_1"),
            exercise("ex_break_2"),
        ],
        "exercises": [
            predict("ex_break_1", "Что выведет программа?", "for n in range(1, 10):\n    if n == 3:\n        break\n    print(n)", "1\n2", ["Печатаем до 3.", "На 3 цикл прерывается.", "3 не печатается."]),
            choice("ex_break_2", "Что делает break?", [("a", "Пропускает итерацию"), ("b", "Прерывает цикл"), ("c", "Завершает программу")], "b", ["break — не continue.", "Он выходит из цикла.", "Программа продолжается после цикла."]),
        ],
    },
    "lsn_continue": {
        "blocks": [
            text("continue пропускает остаток текущей итерации и переходит к следующей."),
            code("for n in range(1, 6):\n    if n % 2 == 0:\n        continue\n    print(n)", "1\n3\n5"),
            exercise("ex_continue_1"),
            exercise("ex_continue_2"),
        ],
        "exercises": [
            predict("ex_continue_1", "Что выведет программа?", "for n in range(1, 6):\n    if n % 2 == 0:\n        continue\n    print(n)", "1\n3\n5", ["Чётные пропускаются.", "Печатаются нечётные.", "1, 3, 5."]),
            fill("ex_continue_2", "Пропусти чётные числа.", "if n % 2 == 0:\n    ___", ["break", "continue", "pass"], "continue", ["Нужно пропустить итерацию.", "break завершит цикл.", "Нужен continue."]),
        ],
    },
    # ------------------------------------------------------------------ M5
    "lsn_def": {
        "blocks": [
            text("Функция — это именованный блок кода. Она объявляется через def и вызывается по имени."),
            code('def greet():\n    print("Привет")\n\ngreet()', "Привет"),
            exercise("ex_def_1"),
            exercise("ex_def_2"),
        ],
        "exercises": [
            predict("ex_def_1", "Что выведет программа?", 'def greet():\n    print("Привет")\n\ngreet()', "Привет", ["Функция объявлена.", "Затем вызвана.", "Она печатает Привет."]),
            fill("ex_def_2", "Вставь ключевое слово объявления функции.", "___ greet():\n    print(\"Привет\")", ["def", "func", "function"], "def", ["В Python функции объявляются через def.", "Это не func.", "Нужен def."]),
        ],
    },
    "lsn_args": {
        "blocks": [
            text("Аргументы — данные, которые функция получает при вызове."),
            code('def greet(name):\n    print("Привет,", name)\n\ngreet("Аня")', "Привет, Аня"),
            exercise("ex_args_1"),
            exercise("ex_args_2"),
        ],
        "exercises": [
            predict("ex_args_1", "Что выведет программа?", 'def greet(name):\n    print("Привет,", name)\n\ngreet("Миша")', "Привет, Миша", ["name принимает значение аргумента.", "При вызове передали Миша.", "Вывод: Привет, Миша."]),
            choice("ex_args_2", "Сколько аргументов принимает greet в примере?", [("a", "0"), ("b", "1"), ("c", "2")], "b", ["Посмотри на скобки def.", "Внутри name.", "Один аргумент."]),
        ],
    },
    "lsn_return": {
        "blocks": [
            text("return возвращает значение из функции. print только показывает его, но не возвращает."),
            code("def add(a, b):\n    return a + b\n\nresult = add(2, 3)\nprint(result)", "5"),
            callout("print vs return", "print показывает значение. return отдаёт его в место вызова.", "warning"),
            exercise("ex_return_1"),
            exercise("ex_return_2"),
        ],
        "exercises": [
            predict("ex_return_1", "Что выведет программа?", "def add(a, b):\n    return a + b\n\nprint(add(2, 3))", "5", ["Функция возвращает сумму.", "print выводит результат.", "Будет 5."]),
            find("ex_return_2", "Найди строку, из-за которой result будет None.", "def add(a, b):\n    print(a + b)\n\nresult = add(2, 3)\nprint(result)", 2, "print ничего не возвращает, поэтому result = None.", ["Функция должна вернуть значение.", "print не return.", "Замени print на return."]),
        ],
    },
    "lsn_scope": {
        "blocks": [
            text("Переменная, созданная внутри функции, локальна. Снаружи её не видно."),
            code("def f():\n    x = 10\n    print(x)\n\nf()", "10"),
            callout("Лучше возвращать", "Не меняй глобальные переменные без нужды. Верни результат через return.", "info"),
            exercise("ex_scope_1"),
            exercise("ex_scope_2"),
        ],
        "exercises": [
            predict("ex_scope_1", "Что выведет программа?", "x = 5\ndef f():\n    x = 10\n    print(x)\n\nf()\nprint(x)", "10\n5", ["Внутри функции своя x.", "Снаружи остаётся 5.", "Сначала 10, потом 5."]),
            choice("ex_scope_2", "Где существует переменная, созданная внутри функции?", [("a", "Везде"), ("b", "Только внутри функции"), ("c", "Только после вызова")], "b", ["Это локальная переменная.", "Снаружи её нет.", "Она живёт внутри функции."]),
        ],
    },
    # ------------------------------------------------------------------ M6
    "lsn_lists": {
        "blocks": [
            text("Список — упорядоченный изменяемый набор. Элементы индексируются с нуля."),
            code('tasks = ["учёба", "спорт"]\ntasks.append("сон")\nprint(tasks)\nprint(tasks[0])', "['учёба', 'спорт', 'сон']\nучёба"),
            exercise("ex_lists_1"),
            exercise("ex_lists_2"),
        ],
        "exercises": [
            predict("ex_lists_1", "Что выведет программа?", 'items = ["a", "b"]\nprint(items[0])', "a", ["Индексы начинаются с 0.", "items[0] — первый элемент.", "Это a."]),
            fill("ex_lists_2", "Добавь элемент в конец списка.", "items = [1, 2]\nitems.___(3)", ["append", "add", "push"], "append", ["У списков есть метод append.", "add — для множеств.", "Нужен append."]),
        ],
    },
    "lsn_tuples": {
        "blocks": [
            text("Кортеж похож на список, но его нельзя изменить после создания."),
            code('point = (10, 20)\nprint(point[0])\nprint(point)', "10\n(10, 20)"),
            callout("Неизменяемость", "point[0] = 99 вызовет ошибку TypeError.", "warning"),
            exercise("ex_tuples_1"),
            exercise("ex_tuples_2"),
        ],
        "exercises": [
            predict("ex_tuples_1", "Что выведет программа?", "point = (3, 4)\nprint(point[1])", "4", ["Индекс 1 — второй элемент.", "Это 4.", "Кортеж не мешает читать."]),
            choice("ex_tuples_2", "Можно ли изменить элемент кортежа?", [("a", "Да"), ("b", "Нет")], "b", ["Кортеж неизменяемый.", "Присваивание вызовет ошибку.", "Нет."]),
        ],
    },
    "lsn_sets": {
        "blocks": [
            text("Множество хранит уникальные значения. Порядок не гарантируется."),
            code("numbers = {1, 2, 2, 3}\nprint(numbers)\nprint(2 in numbers)", "{1, 2, 3}\nTrue"),
            exercise("ex_sets_1"),
            exercise("ex_sets_2"),
        ],
        "exercises": [
            predict("ex_sets_1", "Сколько уникальных элементов в множестве?", "numbers = {1, 2, 2, 3}\nprint(len(numbers))", "3", ["Дубликаты удаляются.", "Остаются 1, 2, 3.", "Длина 3."]),
            fill("ex_sets_2", "Создай множество из списка.", "unique = ___(numbers)", ["set", "list", "tuple"], "set", ["Нужна функция set.", "list создаст список.", "Нужен set."]),
        ],
    },
    "lsn_dicts": {
        "blocks": [
            text("Словарь хранит пары ключ → значение. Ключи уникальны."),
            code('prices = {"хлеб": 50, "молоко": 80}\nprint(prices["хлеб"])\nprices["сыр"] = 200\nprint(prices)', "50\n{'хлеб': 50, 'молоко': 80, 'сыр': 200}"),
            callout("get", "Если ключа может не быть, используй prices.get(\"сыр\", 0).", "info"),
            exercise("ex_dicts_1"),
            exercise("ex_dicts_2"),
            exercise("ex_dicts_3"),
        ],
        "exercises": [
            predict("ex_dicts_1", "Что выведет программа?", 'prices = {"хлеб": 50}\nprint(prices["хлеб"])', "50", ["Ключ хлеб.", "Значение 50.", "Выведется 50."]),
            fill("ex_dicts_2", "Добавь новый ключ.", 'prices = {"хлеб": 50}\nprices[___] = 80', ['"молоко"', "молоко", "80"], '"молоко"', ["Ключ — строка.", "Нужны кавычки.", "Это \"молоко\"."]),
            code_task(
                "ex_dicts_3",
                "Посчитай суммы по категориям.",
                "Дан словарь расходов. Выведи общую сумму.",
                'expenses = {"еда": 250, "транспорт": 100}\n# выведи сумму\n',
                "350",
                'expenses = {"еда": 250, "транспорт": 100}\nprint(sum(expenses.values()))',
                ["У словаря есть values().", "sum() складывает числа.", "Нужно print(sum(...))."],
            ),
        ],
    },
    # ------------------------------------------------------------------ checkpoints
    "chk_01": {
        "blocks": [
            text("Чекпоинт модуля 1. Проверь, что понимаешь запуск программы, print и input."),
            exercise("ex_chk01_1"),
            exercise("ex_chk01_2"),
        ],
        "exercises": [
            predict("ex_chk01_1", "Что выведет программа?", 'print("a", "b", sep="+")', "a+b", ["sep меняет разделитель.", "Разделитель +.", "a+b."]),
            choice("ex_chk01_2", "Что вернёт input()?", [("a", "str"), ("b", "int"), ("c", "зависит от ввода")], "a", ["input всегда возвращает строку.", "Даже для чисел.", "str."]),
        ],
    },
    "chk_02": {
        "blocks": [
            text("Чекпоинт модуля 2. Переменные, числа, строки и преобразование типов."),
            exercise("ex_chk02_1"),
            exercise("ex_chk02_2"),
        ],
        "exercises": [
            predict("ex_chk02_1", "Что выведет программа?", 'print("3" + "4")', "34", ["Оба значения — строки.", "+ склеивает.", "34."]),
            find("ex_chk02_2", "Найди строку с ошибкой.", 'age = "18"\nprint(age + 1)', 2, "Строку и число нельзя сложить без int().", ["input/строка.", "Нужен int(age).", "Ошибка во второй строке."]),
        ],
    },
    "chk_03": {
        "blocks": [
            text("Чекпоинт модуля 3. Сравнения, логика и ветвление."),
            exercise("ex_chk03_1"),
            exercise("ex_chk03_2"),
        ],
        "exercises": [
            predict("ex_chk03_1", "Что выведет программа?", 'score = 75\nif score >= 90:\n    print("5")\nelif score >= 70:\n    print("4")\nelse:\n    print("3")', "4", ["90 не выполнено.", "75 >= 70.", "Ветка elif."]),
            choice("ex_chk03_2", "Что делает else?", [("a", "Проверяет условие"), ("b", "Выполняется, если все условия ложны"), ("c", "Прерывает программу")], "b", ["У else нет условия.", "Это запасная ветка.", "Она срабатывает после ложных условий."]),
        ],
    },
    "chk_04": {
        "blocks": [
            text("Чекпоинт модуля 4. while, for, range, break и continue."),
            exercise("ex_chk04_1"),
            exercise("ex_chk04_2"),
        ],
        "exercises": [
            predict("ex_chk04_1", "Что выведет программа?", "for i in range(1, 4):\n    print(i)", "1\n2\n3", ["range(1,4) не включает 4.", "Будут 1, 2, 3.", "Каждое на новой строке."]),
            choice("ex_chk04_2", "Что делает continue?", [("a", "Прерывает цикл"), ("b", "Пропускает итерацию"), ("c", "Завершает программу")], "b", ["continue не break.", "Он переходит к следующей итерации.", "Пропускает остаток тела."]),
        ],
    },
    "chk_05": {
        "blocks": [
            text("Чекпоинт модуля 5. Функции, аргументы, return и область видимости."),
            exercise("ex_chk05_1"),
            exercise("ex_chk05_2"),
        ],
        "exercises": [
            predict("ex_chk05_1", "Что выведет программа?", "def add(a, b):\n    return a + b\n\nprint(add(2, 3))", "5", ["Функция возвращает сумму.", "print выводит 5.", "2 + 3 = 5."]),
            find("ex_chk05_2", "Найди строку, из-за которой result = None.", "def add(a, b):\n    print(a + b)\n\nresult = add(2, 3)", 2, "print не возвращает значение.", ["Нужен return.", "print только показывает.", "Замени print на return."]),
        ],
    },
    "chk_06": {
        "blocks": [
            text("Чекпоинт модуля 6. Списки, кортежи, множества и словари."),
            exercise("ex_chk06_1"),
            exercise("ex_chk06_2"),
        ],
        "exercises": [
            predict("ex_chk06_1", "Что выведет программа?", 'items = ["a", "b"]\nprint(items[1])', "b", ["Индекс 1 — второй элемент.", "Это b.", "Списки индексируются с 0."]),
            choice("ex_chk06_2", "Какая структура хранит пары ключ → значение?", [("a", "list"), ("b", "tuple"), ("c", "dict")], "c", ["Это словарь.", "Ключи и значения.", "dict."]),
        ],
    },
    "prj_expenses": {
        "blocks": [
            text("Итоговый проект: консольный трекер расходов. Ты применяешь ввод, условия, циклы, функции и словарь."),
            text("Команды: add — добавить расход, total — общая сумма, report — суммы по категориям, exit — выход."),
            callout("Критерии", "Программа запускается, команды работают, некорректная сумма не ломает ввод, используются минимум 2 функции.", "info"),
            exercise("ex_project_1"),
        ],
        "exercises": [
            code_task(
                "ex_project_1",
                "Собери минимальную версию трекера расходов.",
                "Спроси категорию и сумму, выведи итог. Используй словарь и функцию.",
                'expenses = {}\n\n# добавь расход и выведи сумму\n',
                "250",
                'expenses = {}\ncategory = input("Категория: ")\namount = int(input("Сумма: "))\nexpenses[category] = amount\nprint(sum(expenses.values()))',
                ["Создай словарь.", "Получи категорию и сумму.", "Сложи значения через sum()."],
                stdin=["еда", "250"],
            )
        ],
    },
}
