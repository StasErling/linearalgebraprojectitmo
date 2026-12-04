import csv
import sys
from itertools import product
from math import sqrt
from pathlib import Path

Q = [0.6, 0.4, 0.1, 0.5]
OBJECTS = {
    'a': [0.8, 0.2, -0.1, 0.5],
    'b': [0.7, 0.3, 0.0, 0.6],
    'c': [-0.2, 0.9, 0.4, -0.3]
}
OUTPUT = Path(__file__).parent


# Основные математические функции

def dot(x, y):
    if len(x) != len(y):
        raise ValueError("Размерности векторов не совпадают")
    total = 0
    for i in range(len(x)):
        total += x[i] * y[i]
    return total


def norm(x):
    return sqrt(dot(x, x))


def cosine(x, y):
    denominator = norm(x) * norm(y)
    if denominator == 0:
        raise ValueError("Косинус для нулевого вектора не определён")
    return dot(x, y) / denominator


# Создание запроса с шумом

def noisy_query(epsilon, signs):
    query = []
    for i in range(len(Q)):
        query.append(Q[i] + epsilon * signs[i])
    return query


# Вычисление близостей и поиск лидера

def result(label, query):
    scores = []
    for vector in OBJECTS.values():
        scores.append(cosine(query, vector))

    best = max(scores)
    leaders = []
    for name, score in zip(OBJECTS, scores):
        if abs(score - best) < 1e-12:
            leaders.append(name)
    return [label] + query + scores + [', '.join(leaders)]


# Граница устойчивости лидера b относительно конкурента

def threshold(name):
    b = OBJECTS['b']
    v = OBJECTS[name]
    length_b = norm(b)
    length_v = norm(v)
    difference = []
    signs = []
    total = 0
    for i in range(len(Q)):
        d = b[i] / length_b - v[i] / length_v
        difference.append(d)
        total += abs(d)
        # Выбираем знак ошибки, уменьшающий преимущество b.
        if d > 0:
            signs.append(-1)
        else:
            signs.append(1)
    level = dot(Q, difference) / total
    return level, signs


def sign_label(signs):
    labels = []
    for sign in signs:
        labels.append('+' if sign == 1 else '−')
    return '(' + ', '.join(labels) + ')'


# Сохранение результатов в таблицу

def write_table(filename, rows):
    header = ['Сценарий', 'q1', 'q2', 'q3', 'q4', 'cos_a', 'cos_b', 'cos_c', 'Лидер']
    with open(OUTPUT / filename, 'w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file, delimiter=';')
        writer.writerow(header)
        writer.writerows(rows)


# Построение графиков

def draw(critical, signs, missing_fourth):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {'a': '#BC4D22', 'b': '#215B9B', 'c': '#367858', 'q': '#693F85'}
    vectors = OBJECTS.copy()
    vectors['q'] = Q
    vectors['q (x4 = 0)'] = missing_fourth

    fig, ax = plt.subplots(figsize=(7, 5), layout='constrained')
    offsets = [(6, -12), (5, 7), (-6, -14), (-16, 8), (6, -16)]
    for (name, vector), offset in zip(vectors.items(), offsets):
        color = colors.get(name, colors['q'])
        style = '-' if name != 'q (x4 = 0)' else '--'
        tip = (vector[0], vector[3])
        ax.annotate('', tip, (0, 0), arrowprops={
            'arrowstyle': '-|>', 'color': color, 'linestyle': style, 'linewidth': 2
        })
        ax.annotate(name, tip, xytext=offset, textcoords='offset points', color=color)
    ax.set(title='2D-проекция векторов', xlabel='Координата 1', ylabel='Координата 4',
           xlim=(-0.34, 0.94), ylim=(-0.4, 0.72), aspect='equal')
    ax.axhline(0, color='0.7')
    ax.axvline(0, color='0.7')
    ax.grid(alpha=0.25)
    fig.savefig(OUTPUT / 'projection.png', dpi=300)
    fig.savefig(OUTPUT / 'projection.svg')
    plt.close(fig)

    # Две модели шума: одинаковые знаки и наихудшее направление.
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout='constrained')
    levels = []
    for i in range(251):
        levels.append(i / 1000)

    for ax, direction in zip(axes, ([1, 1, 1, 1], signs)):
        for name, style in zip(OBJECTS, ('--', '-', '-.')):
            scores = []
            for epsilon in levels:
                query = noisy_query(epsilon, direction)
                scores.append(cosine(query, OBJECTS[name]))
            ax.plot(levels, scores, style, color=colors[name], label=name)
        ax.set(title=f's = {sign_label(direction)}', xlabel='Уровень шума ε',
               xlim=(0, 0.25), ylim=(-0.31, 1.07))
        ax.grid(alpha=0.25)
    axes[0].set_ylabel('Косинусная близость')
    axes[0].legend()
    axes[0].axvline(0.1, color='0.5', linestyle=':')
    axes[1].axvline(critical, color='0.5', linestyle=':')
    score = cosine(noisy_query(critical, signs), OBJECTS['a'])
    axes[1].scatter(critical, score, color='black', zorder=5)
    axes[1].annotate(f'Ничья при ε = {critical:.2f}', (critical, score),
                     xytext=(0.12, 0.7), arrowprops={'arrowstyle': '->'})
    fig.savefig(OUTPUT / 'noise.png', dpi=300)
    fig.savefig(OUTPUT / 'noise.svg')
    plt.close(fig)


def main():
    # Эксперимент 1: исходный запрос и потеря каждой координаты.
    table_1 = [result('Исходный запрос', Q)]
    for i in range(len(Q)):
        query = Q.copy()
        query[i] = 0
        table_1.append(result(f'Занулена координата {i + 1}', query))

    # Эксперимент 2: аналитический порог и проверка по обе стороны.
    limit_a, signs_a = threshold('a')
    limit_c, _ = threshold('c')
    critical = round(limit_a, 12)
    assert limit_a < limit_c
    print(f'Порог относительно a: {limit_a:.4f}')
    print(f'Порог относительно c: {limit_c:.4f}')

    table_2 = [result('ε = 0,100, s = (+, +, +, +)', noisy_query(0.1, [1, 1, 1, 1]))]
    for epsilon in (critical - 0.001, critical, critical + 0.001):
        label = f'ε = {epsilon:.3f}'.replace('.', ',') + ', s = ' + sign_label(signs_a)
        table_2.append(result(label, noisy_query(epsilon, signs_a)))

    # Перебираем все 16 комбинаций знаков при ε = 0,1.
    wins_b = 0
    ties = 0
    for signs in product((-1, 1), repeat=4):
        row = result('', noisy_query(0.1, signs))
        if row[-1] == 'b':
            wins_b += 1
        elif row[-1] == 'a, b':
            ties += 1
    print(f'При ε = 0,1: побед b - {wins_b}, ничьих - {ties}')

    assert wins_b == 15 and ties == 1
    assert [row[-1] for row in table_1] == ['b', 'b', 'a, b', 'b', 'a']
    assert [row[-1] for row in table_2] == ['b', 'b', 'a, b', 'a']

    write_table('table_1_missing_features.csv', table_1)
    write_table('table_2_noise.csv', table_2)
    for row in table_1 + table_2:
        print(row[0], ':', row[-1])

    if '--tables-only' not in sys.argv:
        draw(critical, signs_a, table_1[4][1:5])
    print('Готово. Проверки пройдены, результаты сохранены.')


if __name__ == '__main__':
    main()
