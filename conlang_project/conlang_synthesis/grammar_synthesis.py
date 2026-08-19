"""
Блок 4: Синтез грамматики -- формальное разрешение конфликта критериев.

Соответствует разделу 4 документа. Реализованы:
  - вариант C: Теория оптимальности (GEN/EVAL/CON) -- полноценно, это
    настоящий алгоритм OT-конкуренции методом строгого доминирования,
    а не упрощение;
  - вариант B: граница Парето -- полноценно, стандартный алгоритм
    поиска недоминируемых решений.

Взвешенная сумма (вариант A) не реализована как отдельный класс -- она
тривиальна (sum(w_i * критерий_i)) и в документе приведена именно как
вариант, который НЕ рекомендуется по умолчанию (веса прячут ценностной
выбор внутри "объективного" числа).
"""

from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Constraint:
    name: str
    rank: int                 # меньше = выше приоритет (оценивается раньше)
    violations: callable       # candidate -> int


def GEN(source_candidates: list) -> list:
    """
    Порождающая функция. В простейшем и наиболее прозрачном варианте
    множество кандидатов -- это то, что реально предлагают исходные
    языки (плюс явно сконструированные "компромиссные" варианты,
    которые вызывающий код может добавить отдельно). GEN сознательно
    не пытается порождать произвольные структуры "из ничего" -- это
    сделало бы пространство кандидатов неограниченным и небезопасным
    для автоматического синтеза.
    """
    seen = []
    for c in source_candidates:
        if c not in seen:
            seen.append(c)
    return seen


def EVAL(candidates: list, constraints: list):
    """
    Настоящая OT-оценка методом строгого доминирования: кандидаты
    сортируются по ограничениям в порядке ранга; на каждом шаге
    остаются только кандидаты с минимальным числом нарушений текущего
    ограничения; если остался один -- он и есть победитель.
    Возвращает (победитель, трассировка) -- трассировка (tableau)
    нужна, чтобы решение можно было объяснить, а не просто получить.
    """
    if not candidates:
        raise ValueError("EVAL получил пустое множество кандидатов")

    ranked = sorted(constraints, key=lambda c: c.rank)
    surviving = list(candidates)
    tableau = []

    for constraint in ranked:
        scored = [(c, constraint.violations(c)) for c in surviving]
        tableau.append({
            "constraint": constraint.name,
            "scores": {str(c): v for c, v in scored},
        })
        min_violations = min(v for _, v in scored)
        surviving = [c for c, v in scored if v == min_violations]
        if len(surviving) == 1:
            break

    tableau.append({"tied_candidates_remaining": len(surviving)})
    return surviving[0], {"ranking": [c.name for c in ranked], "tableau": tableau}


# --- Готовые ограничения, соответствующие критериям из документа ---

def make_faith_existing(is_attested_anywhere) -> Constraint:
    """
    FAITH-EXISTING: жёстко штрафует конструкции, не засвидетельствованные
    ни в одном исходном языке -- главный формальный барьер против
    эсперантообразной "изобретённости" (принцип интерславянского).
    При нынешней консервативной реализации GEN (кандидаты берутся
    только из исходных языков) это ограничение тривиально выполняется
    всегда -- оно становится содержательным именно тогда, когда GEN
    расширяется до предложения "смешанных"/выведенных кандидатов,
    не совпадающих ни с одним исходным языком напрямую.
    """
    return Constraint(
        name="FAITH-EXISTING",
        rank=0,   # самый высокий приоритет
        violations=lambda c: 0 if is_attested_anywhere(c) else 10,
    )


def make_max_commonality(source_supports, n_sources: int) -> Constraint:
    """MAX-COMMONALITY: нарушается один раз за каждый исходный язык,
    НЕ поддерживающий данного кандидата."""
    return Constraint(
        name="MAX-COMMONALITY",
        rank=1,
        violations=lambda c: n_sources - source_supports(c),
    )


def make_min_complexity(structural_cost) -> Constraint:
    """
    MIN-COMPLEXITY: нарушается пропорционально структурной "цене"
    кандидата. structural_cost -- упрощённый прокси (например,
    0 для нулевой стратегии и 1 для любой overt-стратегии); в полной
    системе это должна быть более тонкая метрика (число экспонентов,
    нужен ли новый морфологический класс и т.п.).
    """
    return Constraint(name="MIN-COMPLEXITY", rank=2, violations=structural_cost)


# --- Граница Парето ---

def pareto_frontier(candidates: list, objectives: list, minimize: bool = True) -> list:
    """
    Возвращает недоминируемые решения: кандидат исключается, если
    существует другой кандидат, не хуже него по всем критериям и
    строго лучше хотя бы по одному (объективы -- список функций
    candidate -> float).
    """
    def dominates(s_a, s_b) -> bool:
        if minimize:
            not_worse = all(a <= b for a, b in zip(s_a, s_b))
            strictly_better = any(a < b for a, b in zip(s_a, s_b))
        else:
            not_worse = all(a >= b for a, b in zip(s_a, s_b))
            strictly_better = any(a > b for a, b in zip(s_a, s_b))
        return not_worse and strictly_better

    scored = [(c, [f(c) for f in objectives]) for c in candidates]
    frontier = []
    for c, s in scored:
        if not any(dominates(s2, s) for c2, s2 in scored if c2 is not c):
            frontier.append(c)
    return frontier
