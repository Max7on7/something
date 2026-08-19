"""
conlang_synthesis -- рабочий каркас архитектуры из
hierarchical_conlang_architecture.md.

Каждый модуль соответствует одному блоку документа:
    lrf.py                 -> блок 1  (представление языка)
    alignment.py            -> блок 2  (сопоставление / функц. эквивалентность)
    lexicon_synthesis.py    -> блок 3a (синтез лексики)
    grammar_synthesis.py    -> блок 4  (синтез грамматики, OT + Парето)
    hierarchy.py             -> блок 5  (согласованность по иерархии)
    validation.py            -> блок 6  (валидация)
    output.py                -> блок 7  (читаемый вывод)
    pipeline.py               -> сборка блоков 1-4 в единый синтез узла

См. README.md в корне проекта -- там явно указано, какие части
реализованы как настоящие работающие алгоритмы, а какие являются
честно помеченными заглушками/точками расширения.
"""

from .lrf import (
    Language, PhonemeInventory, LexicalEntry, Category,
    GrammaticalRule, Strategy,
)

__all__ = [
    "Language",
    "PhonemeInventory",
    "LexicalEntry",
    "Category",
    "GrammaticalRule",
    "Strategy",
]
