TAU = (5 ** 0.5 - 1) / 2
CENTER = 0.37
RADIUS = 0.4
GRID_LIMIT = 100000


def value(f, values, x):
    if x not in values:
        if isinstance(f, tuple):
            func, a, b = f
            values[x] = a * func(x) + b
        else:
            values[x] = f(x)
    return values[x]


def start_values(f, a, b):
    values = {}
    value(f, values, a)
    value(f, values, b)
    return values


def finish(f, values, a, b, steps, reason):
    x = (a + b) / 2
    fx = value(f, values, x)
    return {
        "x": x, "fx": fx, "a": a, "b": b, "length": b - a,
        "n": len(values), "iterations": len(steps), "reason": reason,
        "steps": steps, "points": values,
    }


def grid(f, a, b, eps=None, budget=None):
    left = a
    right = b
    if budget is None:
        segments = int((b - a) / eps)
        if segments * eps < b - a:
            segments += 1
        needed = segments + 1
        if needed + 1 > GRID_LIMIT:
            return {"n": 0, "needed": needed, "reason": "лимит сетки", "steps": [], "points": {}}
        if (b - a) / segments >= eps and needed + 2 <= GRID_LIMIT:
            segments += 1
    else:
        segments = budget - 2
        if segments < 1:
            values = start_values(f, a, b)
            return finish(f, values, a, b, [], "бюджет")
    values = start_values(f, a, b)
    xs = [a]
    h = (b - a) / segments
    for i in range(1, segments):
        xs.append(a + i * h)
    xs.append(b)

    best = 0
    best_value = values[a]
    for i in range(1, len(xs)):
        fx = value(f, values, xs[i])
        if fx < best_value:
            best = i
            best_value = fx
    a = xs[max(0, best - 1)]
    b = xs[min(len(xs) - 1, best + 1)]
    reason = "бюджет"
    if eps is not None:
        reason = "точность"
        if b - a > 2 * eps:
            reason = "округление"
    steps = [{"a": left, "b": right, "c": xs[best], "na": a, "nb": b, "type": "сетка"}]
    return finish(f, values, a, b, steps, reason)


def fib_plan(length, eps, budget):
    fib = [0, 1, 1, 2]
    if budget is not None:
        while len(fib) <= budget - 2:
            fib.append(fib[-1] + fib[-2])
    else:
        eta = eps / 8
        while length / fib[-1] > 2 * eps - eta:
            fib.append(fib[-1] + fib[-2])
    return fib


def interval_search(f, a, b, eps, budget, method):
    values = start_values(f, a, b)
    steps = []
    c = None
    d = None
    delta = 2.5e-7
    eta = 1.25e-7
    if eps is not None:
        delta = eps / 4
        eta = eps / 8
    m = None
    first_m = None
    if method == "Фибоначчи":
        fib = fib_plan(b - a, eps, budget)
        m = len(fib) - 1
        first_m = m
    reason = "округление"
    while True:
        length = b - a
        if eps is not None and length <= 2 * eps:
            reason = "точность"
            break
        if m is not None and m < 3:
            if budget is not None:
                reason = "бюджет"
            break
        step_type = method
        if method == "дихотомия":
            middle = (a + b) / 2
            c = middle - delta
            d = middle + delta
        elif method == "золотое":
            if c is None:
                c = b - TAU * length
            if d is None:
                d = a + TAU * length
        elif m == 3:
            if c is None:
                c = d
            if c is None:
                c = (a + b) / 2
            d = c + min(eta, length / 8)
            step_type = "Фибоначчи: последний"
        else:
            if c is None:
                c = a + length * (fib[m - 2] / fib[m])
            if d is None:
                d = a + length * (fib[m - 1] / fib[m])
        if not a < c < d < b:
            break
        cost = 0
        if c not in values:
            cost += 1
        if d not in values:
            cost += 1
        if budget is not None and len(values) + cost > budget - 1:
            reason = "бюджет"
            break
        fc = value(f, values, c)
        fd = value(f, values, d)
        if fc <= fd:
            na = a
            nb = d
            side = "Л"
        else:
            na = c
            nb = b
            side = "П"
        steps.append({
            "a": a, "b": b, "c": c, "d": d, "fc": fc, "fd": fd,
            "na": na, "nb": nb, "side": side, "type": step_type, "m": m,
        })
        a = na
        b = nb
        if side == "Л":
            d = c
            c = None
        else:
            c = d
            d = None
        if m is not None:
            m -= 1
    result = finish(f, values, a, b, steps, reason)
    result["m"] = first_m
    return result


def dichotomy(f, a, b, eps=None, budget=None):
    return interval_search(f, a, b, eps, budget, "дихотомия")


def golden(f, a, b, eps=None, budget=None):
    return interval_search(f, a, b, eps, budget, "золотое")


def fibonacci(f, a, b, eps=None, budget=None):
    return interval_search(f, a, b, eps, budget, "Фибоначчи")


def vertex(x, fx, w, fw, v, fv):
    if x == w or x == v or w == v:
        return None
    s1 = (fw - fx) / (w - x)
    s2 = (fv - fw) / (v - w)
    coef = (s2 - s1) / (v - x)
    if coef <= 0:
        return None
    return (x + w) / 2 - s1 / (2 * coef)


def brent(f, a, b, eps):
    values = start_values(f, a, b)
    x = a + (1 - TAU) * (b - a)
    w = x
    v = x
    fx = value(f, values, x)
    fw = fx
    fv = fx
    last = b - a
    small = eps / 8
    steps = []
    reason = "точность"
    while b - a > 2 * eps:
        u = vertex(x, fx, w, fw, v, fv)
        step_type = "парабола"
        if (u is None or not a + small < u < b - small
                or not small <= abs(u - x) < last / 2 or u in values):
            step_type = "золотое"
            if x - a < b - x:
                u = x + (1 - TAU) * (b - x)
            else:
                u = x - (1 - TAU) * (x - a)
        if not a < u < b or x == u:
            reason = "округление"
            break
        fu = value(f, values, u)
        na = a
        nb = b
        if (u < x and fu <= fx) or (u > x and fx <= fu):
            nb = max(u, x)
        else:
            na = min(u, x)
        steps.append({
            "a": a, "b": b, "c": x, "d": u, "fc": fx, "fd": fu,
            "na": na, "nb": nb, "type": step_type,
        })
        a = na
        b = nb
        last = abs(u - x)
        if fu < fx or (fu == fx and u < x):
            v, fv = w, fw
            w, fw = x, fx
            x, fx = u, fu
        elif fu <= fw or w == x:
            v, fv = w, fw
            w, fw = u, fu
        elif fu <= fv or v == x or v == w:
            v, fv = u, fu
    return finish(f, values, a, b, steps, reason)


def f1(x):
    return x


def f2(x):
    return -x


def f3(x):
    return (x - CENTER) ** 2


def f4(x):
    return abs(x - CENTER)


def f5(x):
    return (x - CENTER) ** 4


def f6(x):
    return max(abs(x - CENTER) - RADIUS, 0) ** 2


def f0(x):
    return 1


def boundary(x):
    return (x - 2) ** 2


def g(x):
    return min((x - 1.2) ** 2, (x + 0.8) ** 2 + 0.15)


METHODS = [
    ("Сетка", grid), ("Дихотомия", dichotomy),
    ("Золотое", golden), ("Фибоначчи", fibonacci),
]
TESTS = [
    ("f1", f1, -2, -2, -2), ("f2", f2, 2, 2, -2),
    ("f3", f3, CENTER, CENTER, 0), ("f4", f4, CENTER, CENTER, 0),
    ("f5", f5, CENTER, CENTER, 0),
    ("f6", f6, CENTER - RADIUS, CENTER + RADIUS, 0),
]
EPS = (1e-2, 1e-4, 1e-6)


def errors(x, fx, left, right, fmin):
    return max(left - x, x - right, 0), fx - fmin


def analysis_row(result, left, right, fmin):
    row = {}
    for key in result:
        if key != "steps" and key != "points":
            row[key] = result[key]
    if result["n"] > 0:
        row["ex"], row["ef"] = errors(result["x"], result["fx"], left, right, fmin)
    return row


def trace(file, title, result):
    file.write("\n" + title + "\n")
    file.write("Вычисленные точки x, f(x) в порядке обращений\n")
    for x, fx in result["points"].items():
        file.write(f"{x!r}, {fx!r}\n")
    file.write("Шаги и интервалы\n")
    for k, step in enumerate(result["steps"], 1):
        file.write(f"{k}: {step!r}\n")


def comparisons(log, tests, requests, budget=False):
    rows = []
    for name, f, left, right, fmin in tests:
        for request in requests:
            for label, method in METHODS:
                if budget:
                    result = method(f, -2, 2, budget=request)
                else:
                    result = method(f, -2, 2, eps=request)
                row = analysis_row(result, left, right, fmin)
                row["function"] = name
                row["method"] = label
                row["request"] = request
                rows.append(row)
                mode = "бюджет" if budget else "точность"
                trace(log, f"{name}, {label}, {mode} {request}", result)
    return rows


def nonunimodal(log):
    rows = []
    for a in (-2, 0.5):
        for label, method in METHODS:
            result = method(g, a, 2, eps=1e-4)
            row = analysis_row(result, 1.2, 1.2, 0)
            row["start"] = a
            row["method"] = label
            row["lost"] = None
            row["history"] = result["steps"]
            if label != "Сетка":
                for k, step in enumerate(result["steps"], 1):
                    if not step["na"] <= 1.2 <= step["nb"]:
                        row["lost"] = k, step
                        break
            rows.append(row)
            trace(log, f"g, [{a}, 2], {label}", result)
    return rows


def scaled(log):
    rows = []
    for name, f in (("f3", f3), ("f5", f5)):
        base = golden(f, -2, 2, eps=1e-6)
        for a in (1e-12, 1, 1e12):
            for b in (0, 1e16):
                result = golden((f, a, b), -2, 2, eps=1e-6)
                x = result["x"]
                row = analysis_row(result, CENTER, CENTER, b)
                row["function"] = name
                row["A"] = a
                row["B"] = b
                row["ef_orig"] = f(x)
                row["different"] = None
                row["equal"] = 0
                for k, step in enumerate(result["steps"], 1):
                    if step["fc"] == step["fd"]:
                        row["equal"] += 1
                    if k <= len(base["steps"]) and row["different"] is None:
                        old = base["steps"][k - 1]
                        if step["side"] != old["side"]:
                            row["different"] = k, old, step
                rows.append(row)
                trace(log, f"{name}, A={a!r}, B={b!r}", result)
    return rows


def brent_table(log):
    rows = []
    for name, f in (("f3", f3), ("f4", f4), ("f5", f5)):
        for eps in (1e-4, 1e-6):
            for label, method in (("Золотое", golden), ("Брент", brent)):
                result = method(f, -2, 2, eps)
                row = analysis_row(result, CENTER, CENTER, 0)
                row["function"] = name
                row["method"] = label
                row["request"] = eps
                row["parabolic"] = 0
                for step in result["steps"]:
                    if step["type"] == "парабола":
                        row["parabolic"] += 1
                rows.append(row)
                trace(log, f"{name}, {label}, {eps}", result)
    return rows


def run():
    with open("lab2-history.txt", "w", encoding="utf-8") as log:
        data = {"lengths": {}}
        for name, method in METHODS[1:]:
            result = method(f3, -2, 2, eps=1e-6)
            data["lengths"][name] = result
            trace(log, "Сокращение интервала, " + name, result)
        data["accuracy"] = comparisons(log, TESTS, EPS)
        data["budget"] = comparisons(log, [TESTS[2], TESTS[5]], (10, 20, 40), True)
        data["extra"] = comparisons(
            log, [("f0", f0, -2, 2, 1), ("край", boundary, 2, 2, 0)], (1e-4,),
        )
        data["g"] = nonunimodal(log)
        data["scale"] = scaled(log)
        data["brent"] = brent_table(log)
    with open("lab2-results.txt", "w", encoding="utf-8") as file:
        file.write("{\n")
        for name, rows in data.items():
            file.write(f"    {name!r}: {rows!r},\n")
        file.write("}\n")
    return data


def draw(data):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for name, result in data["lengths"].items():
        lengths = [4]
        ratios = []
        for step in result["steps"]:
            new_length = step["nb"] - step["na"]
            ratios.append(new_length / lengths[-1])
            lengths.append(new_length)
        axes[0].semilogy(range(len(lengths)), lengths, marker=".", label=name)
        axes[1].plot(range(1, len(lengths)), ratios, marker=".", label=name)
    axes[0].set(xlabel="Шаг k", ylabel="Длина интервала Lₖ")
    axes[1].set(xlabel="Номер сокращения", ylabel="Отношение соседних длин")
    axes[1].axhline(TAU, color="gray", linestyle=":", linewidth=1)
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend()
    fig.tight_layout()
    fig.savefig("lab2-lengths.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(11, 6), sharex=True, sharey=True)
    for i, test in enumerate(TESTS):
        name = test[0]
        ax = axes[i // 3][i % 3]
        for method, _ in METHODS:
            xs = []
            ys = []
            for row in data["accuracy"]:
                if row["function"] == name and row["method"] == method and row["n"]:
                    xs.append(row["request"])
                    ys.append(row["n"])
            ax.loglog(xs, ys, marker="o", markersize=3, label=method)
        ax.set_title(name)
        ax.grid(alpha=0.25)
    axes[0][0].invert_xaxis()
    fig.supxlabel("Точность εₓ")
    fig.supylabel("Вычисления функции")
    axes[0][0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig("lab2-accuracy.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(11, 6))
    fields = ("length", "ex", "ef")
    labels = ("Длина L", "Ошибка по x", "Ошибка по f")
    for i, name in enumerate(("f3", "f6")):
        for j, field in enumerate(fields):
            ax = axes[i][j]
            for method, _ in METHODS:
                xs = []
                ys = []
                for row in data["budget"]:
                    if row["function"] == name and row["method"] == method:
                        xs.append(row["n"])
                        ys.append(row[field])
                ax.plot(xs, ys, marker="o", markersize=3, label=method)
            ax.set_title(name + ". " + labels[j])
            ax.set_yscale("symlog", linthresh=1e-12)
            ax.grid(alpha=0.25)
    fig.supxlabel("Фактические вычисления функции")
    axes[0][0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig("lab2-budget.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for i, a in enumerate((-2, 0.5)):
        xs = []
        ys = []
        for j in range(401):
            x = a + j * (2 - a) / 400
            xs.append(x)
            ys.append(g(x))
        axes[i].plot(xs, ys)
        axes[i].scatter([1.2], [0], color="black", label="Глобальный минимум")
        axes[i].set(xlabel="x", ylabel="g(x)", title=f"[{a}, 2]")
        axes[i].legend(fontsize=8)
        axes[i].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig("lab2-g.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(3, 2, figsize=(10, 8), sharex=True)
    for j, a in enumerate((-2, 0.5)):
        for i, pair in enumerate(METHODS[1:]):
            name = pair[0]
            for row in data["g"]:
                if row["start"] == a and row["method"] == name:
                    ax = axes[i][j]
                    left = [a]
                    right = [2]
                    for step in row["history"]:
                        left.append(step["na"])
                        right.append(step["nb"])
                    steps = range(len(left))
                    ax.fill_between(steps, left, right, step="post", alpha=0.38, label="Интервал")
                    ax.axhline(1.2, color="black", linestyle=":", label="Глобальный минимум")
                    ax.set_title(f"{name}, [{a}, 2]")
                    ax.set_ylabel("x")
                    ax.grid(alpha=0.2)
    axes[0][0].legend(fontsize=8)
    fig.supxlabel("Номер итерации")
    fig.tight_layout()
    fig.savefig("lab2-g-history.png", dpi=180)
    plt.close(fig)


draw(run())
