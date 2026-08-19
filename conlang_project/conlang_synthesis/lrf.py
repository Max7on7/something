"""
Блок 1: Language Representation Format (LRF).

Структуры данных для представления языка: фонология, морфология,
синтаксис, лексика. Соответствует разделу 1 архитектурного документа.

ЧТО ЗДЕСЬ РЕАЛЬНО, А ЧТО УПРОЩЕНО:
Полноценный вариант B из документа -- это HPSG/MRS-фрагмент
(например, через LinGO Grammar Matrix) или стратификационная модель
теории "Смысл <-> Текст". Обе требуют либо готовой инфраструктуры
грамматического инжиниринга (Grammar Matrix -- отдельный большой
проект), либо ручной разметки лингвистом. Здесь эти представления
упрощены до размеченных Python-структур, которые:
  - действительно можно сравнивать, версионировать и сериализовать;
  - но НЕ являются исполняемой грамматикой, способной парсить
    произвольные предложения (в отличие от настоящего HPSG-фрагмента).
Метод to_grammar_matrix_choices() -- точка стыковки с реальным
инструментом: черновая проекция в формат анкеты Grammar Matrix
("choices file"); генерация исполняемой грамматики из неё выполняется
уже внешней customization system, а не этим кодом.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Category(str, Enum):
    """Морфологические категории -- расширяемый список."""
    CASE = "case"
    NUMBER = "number"
    GENDER = "gender"
    TENSE = "tense"
    ASPECT = "aspect"
    PERSON = "person"
    DEFINITENESS = "definiteness"
    EVIDENTIALITY = "evidentiality"


class Strategy(str, Enum):
    """
    Каким формальным средством язык выражает категорию --
    ключевая ось для "Задачи 2" (функциональная эквивалентность).
    """
    SYNTHETIC_AFFIX = "synthetic_affix"       # падежное окончание и т.п.
    ANALYTIC_PARTICLE = "analytic_particle"    # отдельное служебное слово
    ADPOSITION = "adposition"                  # предлог/послелог
    WORD_ORDER = "word_order"
    ZERO = "zero"                              # категория не маркируется


@dataclass
class GrammaticalRule:
    """Одно правило: категория -> стратегия выражения + показатели."""
    category: Category
    strategy: Strategy
    exponents: dict = field(default_factory=dict)   # значение -> морфема/слово
    obligatory: bool = True

    def realize(self, value: str) -> str:
        return self.exponents.get(value, "")


@dataclass
class PhonemeInventory:
    consonants: set = field(default_factory=set)
    vowels: set = field(default_factory=set)

    def all_phonemes(self) -> set:
        return self.consonants | self.vowels


@dataclass
class LexicalEntry:
    gloss: str                       # межъязыковой идентификатор значения, напр. "water"
    form: str                         # орфографическая форма
    pos: str = "N"
    cognate_class: Optional[str] = None   # заполняется на этапе 3a


@dataclass
class Language:
    """Полное представление одного узла дерева (или исходного языка)."""
    lang_id: str
    name: str
    phonology: PhonemeInventory = field(default_factory=PhonemeInventory)
    rules: dict = field(default_factory=dict)     # Category -> GrammaticalRule
    lexicon: list = field(default_factory=list)    # list[LexicalEntry]
    word_order: str = "SVO"
    version: int = 0

    def lexicon_by_gloss(self) -> dict:
        out = {}
        for entry in self.lexicon:
            out.setdefault(entry.gloss, []).append(entry)
        return out

    def to_grammar_matrix_choices(self) -> dict:
        """
        Черновая проекция в формат анкеты LinGO Grammar Matrix.
        Реализовано лишь несколько ключевых типологических полей --
        этого достаточно, чтобы показать точку стыковки с реальным
        инструментом, но НЕ достаточно для полноценной грамматики:
        настоящая анкета Grammar Matrix покрывает на порядок больше
        явлений (согласование, TAM, отрицание, координация и т.д.).
        """
        return {
            "word-order": self.word_order,
            "case-marking-categories": [
                c.value for c, r in self.rules.items()
                if r.category == Category.CASE
            ],
            "case-strategy": (
                self.rules[Category.CASE].strategy.value
                if Category.CASE in self.rules else None
            ),
        }
