from src.librarymanager.auth import register_librarian_ui
from src.librarymanager.services import (
    author_service,
    book_service,
    export_service,
    reservation_service,
    user_service,
)
from src.librarymanager.services.sorting import SORT_BY_ALPHABET, SORT_BY_ID


def _ask_id(prompt: str) -> int | None:
    value = input(f"{prompt} (0 — отмена): ").strip()

    if value == "0":
        print("Отменено")
        return None

    if not value.isdigit():
        print("Нужно ввести число")
        return None

    return int(value)


def _ask_sort() -> str:
    print("\nСортировка: 1 — по номеру, 2 — по алфавиту")
    choice = input("Выберите (Enter — по номеру): ").strip()
    return SORT_BY_ALPHABET if choice == "2" else SORT_BY_ID


def _print_books(books, title="Список произведений"):
    if not books:
        print("\nПроизведений нет")
        return False

    print(f"\n{title}:")
    for b in books:
        authors = ", ".join(a.full_name for a in book_service.get_book_authors(b.book_id))
        state = "свободно" if book_service.is_book_available(b.book_id) else "забронировано"
        print(f"{b.book_id}. {b.title} — {authors} (ISBN {b.isbn}) [{state}]")
    return True


def _print_authors(authors, title="Список авторов"):
    if not authors:
        print("\nАвторов нет")
        return False

    print(f"\n{title}:")
    for a in authors:
        print(f"{a.author_id}. {a.full_name}")
    return True


def _print_reservations(reservations, title="Список бронирований"):
    if not reservations:
        print("\nБронирований нет")
        return False

    print(f"\n{title}:")
    for r in reservations:
        book = book_service.get_book_by_id(r.book_id)
        reader = user_service.get_full_name(r.reader_id)
        status = reservation_service.get_status_name(r.status_id)
        print(f"{r.reservation_id}. {book.title} | читатель: {reader} | {r.reserved_at} | {status}")
    return True


def librarian_menu(user):
    while True:
        print(f"\n===== Администратор ({user.login}) =====")
        print("1. Меню произведений")
        print("2. Меню авторов")
        print("3. Меню бронирований")
        print("4. Добавить администратора")
        print("5. Экспорт данных в файлы")
        print("0. Выход")

        choice = input("Выберите действие: ")

        if choice == "1":
            books_menu()
        elif choice == "2":
            authors_menu()
        elif choice == "3":
            reservations_menu(user)
        elif choice == "4":
            register_librarian_ui()
        elif choice == "5":
            export_menu()
        elif choice == "0":
            break
        else:
            print("Неверный выбор")


def reader_menu(user):
    while True:
        print(f"\n===== Читатель ({user.login}) =====")
        print("1. Список произведений")
        print("2. Мои бронирования")
        print("3. Забронировать произведение")
        print("0. Выход")

        choice = input("Выберите действие: ")

        if choice == "1":
            _print_books(book_service.get_all_books(_ask_sort()))
        elif choice == "2":
            _print_reservations(
                reservation_service.get_reader_reservations(user.user_id, _ask_sort()),
                "Мои бронирования",
            )
        elif choice == "3":
            if not _print_books(book_service.get_free_books(), "Свободные произведения"):
                continue
            book_id = _ask_id("ID произведения")
            if book_id is None:
                continue
            try:
                reservation_service.create_reservation(user.user_id, book_id)
                print("Произведение забронировано")
            except ValueError as e:
                print(f"Ошибка: {e}")
        elif choice == "0":
            break
        else:
            print("Неверный выбор")


def authors_menu():
    while True:
        print("\n===== Авторы =====")
        print("1. Добавить")
        print("2. Показать")
        print("3. Удалить")
        print("0. Назад")

        choice = input("Выберите действие: ")

        if choice == "1":
            try:
                author_service.create_author(
                    input("Имя: "), input("Фамилия: "), input("Отчество: ")
                )
                print("Автор добавлен")
            except ValueError as e:
                print(f"Ошибка: {e}")
        elif choice == "2":
            _print_authors(author_service.get_all_authors(_ask_sort()))
        elif choice == "3":
            if not _print_authors(author_service.get_all_authors()):
                continue
            author_id = _ask_id("ID автора")
            if author_id is None:
                continue
            try:
                author_service.delete_author(author_id)
                print("Автор удалён")
            except ValueError as e:
                print(f"Ошибка: {e}")
        elif choice == "0":
            break
        else:
            print("Неверный выбор")


def books_menu():
    while True:
        print("\n===== Произведения =====")
        print("1. Добавить")
        print("2. Показать")
        print("3. Удалить")
        print("0. Назад")

        choice = input("Выберите действие: ")

        if choice == "1":
            if not author_service.get_all_authors():
                print("\nВ системе нет авторов. Сначала добавьте автора.")
                continue

            title = input("Название: ")
            isbn = input("ISBN: ")
            _print_authors(author_service.get_all_authors())
            ids_raw = input("\nВведите ID авторов через запятую: ")

            try:
                author_ids = [int(x) for x in ids_raw.split(",") if x.strip()]
            except ValueError:
                print("Ошибка: ID авторов должны быть числами")
                continue

            try:
                book_service.create_book(title, isbn, author_ids)
                print("Произведение добавлено")
            except ValueError as e:
                print(f"Ошибка: {e}")
        elif choice == "2":
            _print_books(book_service.get_all_books(_ask_sort()))
        elif choice == "3":
            if not _print_books(book_service.get_all_books()):
                continue
            book_id = _ask_id("ID произведения")
            if book_id is None:
                continue
            try:
                book_service.delete_book(book_id)
                print("Произведение удалено")
            except ValueError as e:
                print(f"Ошибка: {e}")
        elif choice == "0":
            break
        else:
            print("Неверный выбор")


def reservations_menu(user):
    while True:
        print("\n===== Бронирования =====")
        print("1. Все бронирования")
        print("2. Принять возврат")
        print("0. Назад")

        choice = input("Выберите действие: ")

        if choice == "1":
            _print_reservations(reservation_service.get_all_reservations(_ask_sort()))
        elif choice == "2":
            active = reservation_service.get_active_reservations()
            if not _print_reservations(active, "Активные бронирования"):
                continue
            reservation_id = _ask_id("ID бронирования")
            if reservation_id is None:
                continue
            try:
                reservation_service.return_book(reservation_id, user.user_id)
                print("Возврат принят")
            except ValueError as e:
                print(f"Ошибка: {e}")
        elif choice == "0":
            break
        else:
            print("Неверный выбор")


def export_menu():
    tables = export_service.get_exportable_tables()

    print("\n===== Экспорт данных =====")
    for i, name in enumerate(tables, start=1):
        print(f"{i}. {export_service.get_table_title(name)} ({name})")

    default = export_service.DEFAULT_TABLE
    choice = input(f"Номер таблицы (Enter — {default}, 0 — отмена): ").strip()

    if choice == "0":
        print("Отменено")
        return

    if not choice:
        table = default
    elif choice.isdigit() and 1 <= int(choice) <= len(tables):
        table = tables[int(choice) - 1]
    else:
        print("Неверный выбор")
        return

    try:
        files = export_service.export_table(table)
    except ValueError as e:
        print(f"Ошибка: {e}")
        return

    print(f"\nДанные таблицы «{table}» сохранены в папку {export_service.OUT_DIR}:")
    for f in files:
        print(f"  {f.name}")
