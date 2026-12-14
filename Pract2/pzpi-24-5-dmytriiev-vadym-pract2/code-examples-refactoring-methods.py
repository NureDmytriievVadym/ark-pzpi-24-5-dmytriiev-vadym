# ============================================================================
# ПЗ2. Методи рефакторингу коду програмного забезпечення (Доповідь 2)
#
# Метод: Replace Exception with Test
#        (Заміна виключення перевіркою умови)
#
# Вихідний проєкт: FlagFortress
# Вихідний файл:
#   Доповідь 2/my projects/FlagFortress/models.py
#   метод GameLevel.delete_object, рядки 575-581 (7 рядків)
#
# Позначки:
#   "До"    - дослівний фрагмент власного коду студента, без змін.
#   "Після" - ЧЕРНЕТКА застосування методу. Студент має перевірити
#             та підтвердити (або скоригувати) цей варіант.
#
# Самоперевірка в кінці файлу запускається командою
#   python3 code-examples-refactoring-methods.py
# і порівнює поведінку обох версій на трьох випадках.
# ============================================================================


class GameObject:
    """Мінімальний стенд замість справжнього GameObject з models.py.

    Потрібен лише для того, щоб файл запускався без pygame та інших
    залежностей проєкту. Поля повторюють ті, що використовує метод:
    список objects у рівні та прапорець deleted в об'єкта.
    """

    def __init__(self, name: str):
        self.name = name
        self.deleted = False

    def __repr__(self) -> str:
        return f"GameObject({self.name!r})"


# ---------------------------------------------------------------------------
# До: дослівний фрагмент models.py, рядки 575-581.
# Клас LevelBefore - лише обгортка для запуску; у вихідному коді цей метод
# належить класу GameLevel, а self.objects - список GameObject.
# ---------------------------------------------------------------------------
class LevelBefore:
    def __init__(self, objects):
        self.objects = list(objects)

    def delete_object(self, o: GameObject):
        try:
            self.objects.remove(o)
        except:
            pass
        
        o.deleted = True


# ---------------------------------------------------------------------------
# Після: ЧЕРНЕТКА. Замість "спробувати й проковтнути будь-який виняток"
# спершу перевіряємо, чи елемент справді є в списку.
#
# Що змінюється:
#   * ValueError від list.remove більше не виникає, отже його не треба ловити;
#   * голе "except:" (перехоплює взагалі все, зокрема KeyboardInterrupt,
#     SystemExit і помилки в __eq__) зникає;
#   * намір методу читається з першого рядка: "видалити, якщо є".
#
# Що НЕ змінюється для штатних випадків (кейси 1-2): об'єкт видаляється зі
# списку, якщо він там був, і в будь-якому разі отримує deleted = True.
#
# Свідома відмінність (кейс 3): якщо __eq__ об'єкта кидає сторонній виняток,
# версія "до" його мовчки ковтає, а версія "після" пропускає далі. Це і є
# мета рефакторингу - не приховувати справжні помилки.
# ---------------------------------------------------------------------------
class LevelAfter:
    def __init__(self, objects):
        self.objects = list(objects)

    def delete_object(self, o: GameObject):
        if o in self.objects:
            self.objects.remove(o)
        o.deleted = True


# ---------------------------------------------------------------------------
# Стенд для самоперевірки: ті самі вхідні дані для обох версій
# ---------------------------------------------------------------------------
class BrokenEquality(GameObject):
    """Об'єкт, порівняння якого падає - імітація помилки в __eq__."""

    __hash__ = None

    def __eq__(self, other):
        raise RuntimeError("__eq__ цього об'єкта кидає виняток (стенд)")


def case_element_present():
    target = GameObject("flag")
    return [target, GameObject("spawn")], target


def case_element_absent():
    return [GameObject("spawn")], GameObject("ghost")


def case_foreign_exception():
    return [GameObject("spawn")], BrokenEquality("broken")


def call_delete(level, o):
    """Викликає delete_object і повертає виняток або None."""
    try:
        level.delete_object(o)
        return None
    except BaseException as exc:  # навмисно широко: фіксуємо, що саме вилетіло
        return exc


def outcome(level_class, objects, target):
    """Стан після виклику: список (за repr), прапорець deleted, тип винятку."""
    level = level_class(objects)
    err = call_delete(level, target)
    return {
        "objects": [repr(o) for o in level.objects],
        "deleted": target.deleted,
        "error": None if err is None else type(err).__name__,
    }


def run_case(title, factory, expect_after_error=None):
    """Порівнює версії "до" і "після" на однаковому вході."""
    objects_before, target_before = factory()
    objects_after, target_after = factory()

    before = outcome(LevelBefore, objects_before, target_before)
    after = outcome(LevelAfter, objects_after, target_after)

    print(title)
    print(f"  до:    objects={before['objects']}, deleted={before['deleted']}, виняток={before['error']}")
    print(f"  після: objects={after['objects']}, deleted={after['deleted']}, виняток={after['error']}")

    if expect_after_error is None:
        assert before == after, f"{title}: поведінка має бути однаковою"
        print("  поведінка однакова: True")
    else:
        # Очікувана й задокументована відмінність: "до" ковтає виняток,
        # "після" зупиняється до встановлення deleted.
        assert before["error"] is None, f"{title}: версія 'до' мала проковтнути виняток"
        assert before["deleted"] is True, f"{title}: версія 'до' встигає поставити deleted"
        assert after["error"] == expect_after_error.__name__, f"{title}: очікували {expect_after_error.__name__}"
        assert after["deleted"] is False, f"{title}: версія 'після' не доходить до deleted"
        assert before["objects"] == after["objects"], f"{title}: списки мають залишитись без змін"
        print("  поведінка однакова: False (свідомо, див. коментар до класу LevelAfter)")
    print("  результат: OK")
    print()


if __name__ == "__main__":
    print("Порівняння delete_object: 'до' (try/except) і 'після' (перевірка входження)")
    print()

    run_case("Кейс 1: елемент є у списку", case_element_present)
    run_case("Кейс 2: елемента немає у списку", case_element_absent)
    run_case("Кейс 3: сторонній виняток із __eq__", case_foreign_exception, RuntimeError)

    print("Усі перевірки пройдено: 3/3.")
