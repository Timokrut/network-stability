import math
import random
from pathlib import Path

import matplotlib.pyplot as plt


N = 100000                          # Число опытов на каждый период
GROUP_P = [0.5, 0.5]                # Вероятности групп, в сумме дают 1
GROUP_RATES = [0.6, 1.2]            # По одному λ на группу
SERIES_RATES = [0.9, 0.9]           # Элементы последовательной схемы
AGING_RATES = [0.9, 0.9]            # Два элемента для обеих схем старения
OUTPUT_DIR = Path(__file__).resolve().parent


def estimate(failures, t, delta):
    """Оценка по формуле (12) из методички"""
    working_now = sum(failure > t for failure in failures)
    working_later = sum(failure > t + delta for failure in failures)
    return (working_now - working_later) / (working_now * delta)


def run_in_rate(t):
    reliability = 0
    density = 0
    for p, rate in zip(GROUP_P, GROUP_RATES):
        working = p * math.exp(-rate * t)
        reliability += working
        density += rate * working
    return density / reliability


def series_rate(t):
    return sum(SERIES_RATES)


def parallel_rate(t):
    a, b = AGING_RATES
    u = math.exp(-a * t)
    v = math.exp(-b * t)
    reliability = u + v - u * v
    density = a * u * (1 - v) + b * v * (1 - u)
    return density / reliability


def switching_rate(t):
    a, b = sorted(AGING_RATES)
    if a == b:  # Распределение Эрланга для двух одинаковых интенсивностей
        return a * a * t / (1 + a * t)
    # При разных интенсивностях сокращаем общий множитель exp(-a*t).
    q = -math.expm1(-(b - a) * t)
    return a * b * q / (b - a + a * q)


def make_graph(title, filename, t_max, models):
    step = t_max / 50
    delta = 0.1 * step
    times = [i * step for i in range(51)]  # Обе границы интервала входят
    fig, ax = plt.subplots(figsize=(8.8, 4.8), layout="constrained")

    print(f"\n{title}  (T = {t_max:g}, шаг = {step:g}, Δt = {delta:g})")
    for name, failures, formula, color, marker, line in models:
        theory = [formula(t) for t in times]
        prefix = f"{name} — " if len(models) > 1 else ""
        ax.plot(times, theory, color=color, linestyle=line, linewidth=2,
                label=prefix + "теория")
        if failures is None:  # Для схемы с переключением строим только теорию
            continue

        working_end = sum(failure > t_max for failure in failures)
        if working_end < 100:
            raise ValueError(f"{name}: уменьшите T, чтобы осталось ≥ 100 систем")
        experiment = [estimate(failures, t, delta) for t in times]
        error = sum(abs(x - y) for x, y in zip(experiment, theory)) / len(times)
        mean_time = sum(failures) / len(failures)
        print(f"{name}: осталось {working_end}, среднее отклонение {error:.3f}, "
              f"средняя наработка {mean_time:.3f}")

        ax.plot(times, experiment, color=color, marker=marker,
                markersize=4.5, markerfacecolor="none", label=prefix + "эксперимент")

    ax.set_title(title, loc="left", fontsize=15, pad=12)
    ax.set_xlabel("Время t, ед. времени")
    ax.set_ylabel("Интенсивность отказов λ(t), 1/ед. времени")
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend(loc="best", framealpha=0.95)
    fig.savefig(OUTPUT_DIR / filename, dpi=175)
    plt.close(fig)


def main():
    random.seed(42) 
    run_in = []
    series = []
    parallel = []

    for _ in range(N):
        # I. Выбираем группу и моделируем время отказа одного элемента.
        rate = random.choices(GROUP_RATES, weights=GROUP_P)[0]
        run_in.append(random.expovariate(rate))

        # II. Все элементы включены, первый отказ останавливает систему.
        element_times = [random.expovariate(rate) for rate in SERIES_RATES]
        series.append(min(element_times))

        # III. Параллельная схема отказывает после отказа обоих элементов.
        element_times = [random.expovariate(rate) for rate in AGING_RATES]
        parallel.append(max(element_times))

    make_graph("I. Приработка", "01_run_in.png", 3.0, [
        ("Приработка", run_in, run_in_rate, "#175987", "o", "-"),
    ])
    make_graph("II. Нормальное функционирование", "02_normal.png", 1.5, [
        ("Последовательная схема", series, series_rate,
         "#175987", "o", "-"),
    ])
    make_graph("III. Старение", "03_aging.png", 4.0, [
        ("Параллельная схема", parallel, parallel_rate, "#175987", "o", "-"),
        ("С переключением (Эрланг)", None, switching_rate, "#a34818", None, "--"),
    ])


if __name__ == "__main__":
    main()
