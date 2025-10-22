import time
import mmh3
import math
import requests
import json
import ipaddress


def get_text(url):
    try:
        response = requests.get(url)
        response.raise_for_status()  # Перевірка на помилки HTTP
        return response.text
    except requests.RequestException as e:
        return None


def iter_ips_from_json_text(text):
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue

        for key in ("remote_addr", "host"):
            ip_str = data.get(key)
            if not ip_str:
                continue
            try:
                ip = ipaddress.ip_address(ip_str)
                yield str(ip)
            except ValueError:
                continue


# Exact unique count using set
def exact_unique_count(ips):
    return len(set(ips))


# HyperLogLog implementation
class HyperLogLog:
    def __init__(self, p=14):
        if not (4 <= p <= 20):
            raise ValueError("p має бути в межах [4..20]")
        self.p = p
        self.m = 1 << p
        self.registers = [0] * self.m
        self.alpha = self._get_alpha()
        self.small_range_correction = 5 * self.m / 2

    def _get_alpha(self):
        if self.m == 16:
            return 0.673
        elif self.m == 32:
            return 0.697
        return 0.7213 / (1.0 + 1.079 / self.m)

    @staticmethod
    def _rho_fixed_width(w: int, width: int) -> int:
        if w == 0:
            return width + 1
        return (width - w.bit_length()) + 1

    def add(self, item):
        x = mmh3.hash(str(item), signed=False)
        j = x >> (32 - self.p)
        w = x & ((1 << (32 - self.p)) - 1)
        rank = self._rho_fixed_width(w, 32 - self.p)
        if rank > self.registers[j]:
            self.registers[j] = rank

    def count(self):
        Z_inv = 0.0
        V = 0
        for r in self.registers:
            if r == 0:
                V += 1
                Z_inv += 1.0
            else:
                Z_inv += 2.0 ** (-r)

        E = self.alpha * (self.m * self.m) / Z_inv

        if E <= self.small_range_correction and V > 0:
            return self.m * math.log(self.m / V)

        return E


def print_results_table(exact, exact_time, estimate, hll_time):
    print("\nРезультати порівняння:")
    header = f"{'':27s}{'Точний підрахунок':>18s}{'HyperLogLog':>14s}"
    row1 = f"{'Унікальні елементи':27s}{exact:18.1f}{estimate:14.1f}"
    row2 = f"{'Час виконання (сек.)':27s}{exact_time:18.3f}{hll_time:14.3f}"
    print(header)
    print(row1)
    print(row2)


if __name__ == "__main__":
    url = "https://drive.google.com/uc?export=download&id=13NUCSG7l_z2B7gYuQubYIpIjJTnwOAOb"
    text = get_text(url)
    if text is None:
        print("Не вдалося отримати текст з URL")
    else:
        ips = list(iter_ips_from_json_text(text))

        # Точна оцінка
        t0 = time.perf_counter()
        exact_count = exact_unique_count(ips)
        exact_time = time.perf_counter() - t0

        # Оцінка за допомогою HyperLogLog
        hll = HyperLogLog(p=14)
        t1 = time.perf_counter()
        for ip in ips:
            hll.add(ip)
        estimated_cardinality = hll.count()
        hll_time = time.perf_counter() - t1

        print_results_table(exact_count, exact_time, estimated_cardinality, hll_time)
