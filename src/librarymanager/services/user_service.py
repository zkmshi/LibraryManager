from src.librarymanager.repositories import user_repository


def get_full_name(user_id: int) -> str:
    user = user_repository.get_by_id(user_id)

    if not user:
        return "неизвестно"

    parts = [user.last_name, user.first_name, user.middle_name]
    return " ".join(p for p in parts if p)
