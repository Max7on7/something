"""
Блок 5: Согласованность по иерархии -- дерево языков и итерация
с неподвижной точкой (вариант C из раздела 5 документа).

Реальная, работающая реализация: контроль сходимости, журнал
итераций для прозрачности, версионирование узлов. Что именно
значит "пересчитать родителя из детей" / "пересмотреть ребёнка по
родителю" -- параметры (функции), которые передаёт вызывающий код
(см. pipeline.py и demo.py) -- сама итерация как управляющая
структура от этого не зависит и является настоящим алгоритмом,
а не заглушкой.
"""

from __future__ import annotations
from dataclasses import dataclass, field
import copy


@dataclass
class LanguageNode:
    node_id: str
    language: object            # Language
    children: list = field(default_factory=list)   # list[LanguageNode]
    parent: object = None        # LanguageNode | None
    version_history: list = field(default_factory=list)

    def add_child(self, child: "LanguageNode") -> None:
        child.parent = self
        self.children.append(child)

    def commit_version(self) -> None:
        self.version_history.append(copy.deepcopy(self.language))
        self.language.version += 1


def converge(
    root: LanguageNode,
    synthesize_from_children,     # list[Language] -> Language
    revise_child,                  # (child_language, parent_language) -> Language
    distance,                       # (Language, Language) -> float
    max_iterations: int = 10,
    tolerance: float = 0.01,
) -> dict:
    """
    Итерация с неподвижной точкой: поочерёдно "решаем родителя по
    текущим детям" и "пересматриваем детей по текущему родителю",
    пока изменение не станет меньше порога или не кончатся итерации.
    Возвращает журнал сходимости -- прозрачность вместо "чёрного ящика".
    """
    log = []
    if not root.children:
        return {"converged": True, "iterations": 0, "log": log,
                "note": "у узла нет детей -- сходиться не с чем"}

    for iteration in range(max_iterations):
        new_language = synthesize_from_children([c.language for c in root.children])
        parent_delta = distance(root.language, new_language)
        root.language = new_language

        max_child_delta = 0.0
        for child in root.children:
            revised = revise_child(child.language, root.language)
            child_delta = distance(child.language, revised)
            max_child_delta = max(max_child_delta, child_delta)
            child.language = revised

        log.append({
            "iteration": iteration,
            "parent_delta": round(parent_delta, 6),
            "max_child_delta": round(max_child_delta, 6),
        })

        if parent_delta < tolerance and max_child_delta < tolerance:
            root.commit_version()
            for child in root.children:
                child.commit_version()
            return {"converged": True, "iterations": iteration + 1, "log": log}

    root.commit_version()
    for child in root.children:
        child.commit_version()
    return {"converged": False, "iterations": max_iterations, "log": log}
