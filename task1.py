import mmh3
from typing import Iterable, Dict, Any


class BloomFilter:

    def __init__(self, size: int = 10000, num_hashes: int = 4) -> None:
        if not isinstance(size, int) or size <= 0:
            raise ValueError("size має бути додатним цілим")
        if not isinstance(num_hashes, int) or num_hashes <= 0:
            raise ValueError("num_hashes має бути додатним цілим")
        self.size = size
        self.num_hashes = num_hashes
        self.bits = [0] * size

    def add(self, item):
        if not item or not isinstance(item, str):
            return False
        for i in range(self.num_hashes):
            index = mmh3.hash(item, i) % self.size
            self.bits[index] = 1

    def __contains__(self, item):
        for i in range(self.num_hashes):
            index = mmh3.hash(item, i) % self.size
            if self.bits[index] == 0:
                return False
        return True


def check_password_uniqueness(
    bloom: BloomFilter, new_passwords: Iterable[str]
) -> Dict[str, str]:
    results: Dict[str, str] = {}
    for pw in new_passwords:
        if pw is None:
            results[pw] = "некоректне значення"
            continue
        s = str(pw)
        if s == "":
            results[pw] = "некоректне значення"
            continue
        if s in bloom:
            results[pw] = "вже використаний"
        else:
            results[pw] = "унікальний"
    return results


if __name__ == "__main__":
    # Ініціалізація фільтра Блума
    bloom = BloomFilter(size=1000, num_hashes=3)

    # Додавання існуючих паролів
    existing_passwords = ["password123", "admin123", "qwerty123"]
    for password in existing_passwords:
        bloom.add(password)

    # Перевірка нових паролів
    new_passwords_to_check = ["password123", "newpassword", "admin123", "guest"]
    results = check_password_uniqueness(bloom, new_passwords_to_check)

    # Виведення результатів
    for password, status in results.items():
        print(f"Пароль '{password}' - {status}.")
