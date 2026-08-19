"""
Блок 2: Сопоставление (функциональная эквивалентность).

Соответствует разделу 2 документа: семантические карты + вариант B
(глубинно-синтаксический уровень МТТ) как теоретический каркас.

ЧТО ЗДЕСЬ РЕАЛЬНО: сопоставление уже размеченных языков по общей
концептуальной карте -- операция "найти доминирующую стратегию по
заданной карте" реализована честно и работает.
ЧТО УПРОЩЕНО: построение самой семантической карты для новой функции
из сырых данных -- задача, которую в реальной типологии решают
эксперты на материале сотен языков (школа Хаспельмата); здесь карта
и разметка задаются как вход, а не выводятся алгоритмом с нуля.
Проекция на глубинно-синтаксический уровень МТТ (to_deep_syntax) --
таблица соответствий-заглушка вместо полной грамматики трансфера,
которая в реальной МТТ отдельна для каждого языка.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from collections import Counter

from .lrf import Language, Category, Strategy


@dataclass
class SemanticMapNode:
    """Один узел концептуального пространства функции, напр. 'definite-known'."""
    node_id: str
    neighbors: set = field(default_factory=set)


@dataclass
class SemanticMap:
    """
    Концептуальная карта для одной грамматической функции
    (в духе Haspelmath 2003). Узлы -- тонкие значения функции,
    рёбра -- типологическая смежность.
    """
    function_name: str
    nodes: dict = field(default_factory=dict)   # node_id -> SemanticMapNode

    def add_node(self, node_id: str, neighbors=None) -> None:
        self.nodes[node_id] = SemanticMapNode(node_id, set(neighbors or []))


@dataclass
class AlignmentResult:
    function_name: str
    strategy_by_language: dict
    dominant_strategy: Strategy
    agreement_ratio: float   # доля языков, использующих доминирующую стратегию


def align_function(languages: list, category: Category) -> AlignmentResult:
    """
    Задача 2 в действии: для заданной грамматической функции определить,
    какой формальной стратегией её выражает каждый язык, и найти
    доминирующую стратегию -- тот самый момент, где "падеж vs предлог
    vs порядок слов" сводятся к одному сравнимому объекту.
    """
    strategy_by_language = {}
    for lang in languages:
        rule = lang.rules.get(category)
        strategy_by_language[lang.lang_id] = rule.strategy if rule else Strategy.ZERO

    counts = Counter(strategy_by_language.values())
    dominant, n = counts.most_common(1)[0]
    return AlignmentResult(
        function_name=category.value,
        strategy_by_language=strategy_by_language,
        dominant_strategy=dominant,
        agreement_ratio=n / len(languages),
    )


# --- Упрощённая проекция на глубинно-синтаксический уровень МТТ ---

class DeepSyntacticRelation:
    """
    Универсальный (в терминах МТТ) набор глубинно-синтаксических
    отношений. В реальной модели их около дюжины, включая семь
    ранжированных актантных; здесь -- минимальный представительный
    набор для демонстрации точки стыковки.
    """
    ACTOR = "I"            # первый актант (обычно агенс)
    PATIENT = "II"          # второй актант (обычно пациенс)
    INDIRECT = "III"        # третий актант
    ATTRIBUTIVE = "ATTR"
    COORDINATIVE = "COORD"


@dataclass
class DeepSyntacticEdge:
    relation: str
    governor_gloss: str
    dependent_gloss: str


_SURFACE_TO_DEEP = {
    "nsubj": DeepSyntacticRelation.ACTOR,
    "agent": DeepSyntacticRelation.ACTOR,
    "obj": DeepSyntacticRelation.PATIENT,
    "dobj": DeepSyntacticRelation.PATIENT,
    "iobj": DeepSyntacticRelation.INDIRECT,
    "amod": DeepSyntacticRelation.ATTRIBUTIVE,
    "conj": DeepSyntacticRelation.COORDINATIVE,
}


def to_deep_syntax(surface_triples: list) -> list:
    """
    Упрощённое отображение поверхностной тройки
    (governor, relation_label, dependent) -- например, из
    Universal Dependencies -- в универсальный глубинно-синтаксический
    уровень. В реальной МТТ это отдельная, нетривиальная грамматика
    трансфера для каждого языка; здесь -- таблица соответствий как
    заглушка, демонстрирующая, где эта грамматика должна подключаться.
    """
    edges = []
    for gov, label, dep in surface_triples:
        rel = _SURFACE_TO_DEEP.get(label)
        if rel:
            edges.append(DeepSyntacticEdge(rel, gov, dep))
    return edges
