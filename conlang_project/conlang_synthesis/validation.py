"""
Блок 6: Валидация -- состоятельность, цена перехода, неоднозначность.

Прямой технический ответ на "Важное ограничение" из исходной
концепции: результат должен быть проверяемым сводом правил,
а не эмбеддингом.

levenshtein, lexical_distance, typological_distance, learning_cost,
check_wellformedness -- настоящие, полностью работающие функции.

llm_functional_check оставлена как явно помеченная точка расширения
для MTOB-подобного теста (Tanzer et al.): скормить языковой модели
только свод правил и словарь и проверить компетентность порождения.
Внутри offline-скрипта без API-ключа это не может быть настоящим
вызовом модели -- честная заглушка с понятным контрактом.
"""

from __future__ import annotations
from dataclasses import dataclass


def levenshtein(a: str, b: str) -> int:
    """Классическое редакционное расстояние -- стандартный алгоритм."""
    n, m = len(a), len(b)
    dp = list(range(m + 1))
    for i in range(1, n + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, m + 1):
            cur = dp[j]
            dp[j] = min(
                dp[j] + 1,
                dp[j - 1] + 1,
                prev + (a[i - 1] != b[j - 1]),
            )
            prev = cur
    return dp[m]


def lexical_distance(lang_a, lang_b) -> float:
    """Средняя нормализованная цена перехода по общей части словаря."""
    dict_a = {e.gloss: e.form for e in lang_a.lexicon}
    dict_b = {e.gloss: e.form for e in lang_b.lexicon}
    shared = set(dict_a) & set(dict_b)
    if not shared:
        return 1.0
    total = 0.0
    for gloss in shared:
        fa, fb = dict_a[gloss], dict_b[gloss]
        total += levenshtein(fa, fb) / max(len(fa), len(fb), 1)
    return total / len(shared)


def typological_distance(lang_a, lang_b) -> float:
    """
    Расстояние по морфосинтаксическим стратегиям -- упрощённый аналог
    вектора lang2vec/URIEL (там реальные векторы строятся по сотням
    типологических признаков сразу из нескольких баз данных).
    """
    cats = set(lang_a.rules) | set(lang_b.rules)
    if not cats:
        return 0.0
    mismatches = 0
    for cat in cats:
        ra = lang_a.rules.get(cat)
        rb = lang_b.rules.get(cat)
        sa = ra.strategy if ra else None
        sb = rb.strategy if rb else None
        if sa != sb:
            mismatches += 1
    return mismatches / len(cats)


@dataclass
class LearningCostReport:
    per_source: dict
    average: float
    worst_case: tuple


def learning_cost(synthesized, sources: list, lexical_weight: float = 0.5) -> LearningCostReport:
    """
    Превращает "минимизирует необходимость изучения новых конструкций"
    в измеряемое число для каждого исходного языка -- и утилитарно
    (среднее), и по худшему случаю (максимин) -- см. обсуждение
    справедливости взвешивания в разделе 4 документа.
    """
    per_source = {}
    for src in sources:
        lex_d = lexical_distance(synthesized, src)
        typ_d = typological_distance(synthesized, src)
        per_source[src.lang_id] = lexical_weight * lex_d + (1 - lexical_weight) * typ_d

    average = sum(per_source.values()) / len(per_source)
    worst = max(per_source.items(), key=lambda kv: kv[1])
    return LearningCostReport(per_source=per_source, average=average, worst_case=worst)


def check_wellformedness(lang) -> list:
    """
    Простые, но настоящие проверки внутренней непротиворечивости:
    полнота фонемного инвентаря по отношению к лексикону. Дублирование
    правил структурно невозможно (rules -- dict по категории), поэтому
    здесь проверяется то, что реально может разойтись: фонемы в словах
    вне объявленного инвентаря.
    """
    problems = []
    inventory = {p.lower() for p in lang.phonology.all_phonemes()}
    if inventory:
        for entry in lang.lexicon:
            for ph in entry.form:
                if ph.lower() not in inventory:
                    problems.append(
                        f"'{entry.form}' ({entry.gloss}): фонема '{ph}' "
                        f"отсутствует в объявленном инвентаре"
                    )
    return problems


def llm_functional_check(rules_and_dictionary: str, test_sentences: list) -> dict:
    """
    ТОЧКА РАСШИРЕНИЯ (не реализована как настоящий вызов модели).

    В духе бенчмарка MTOB (Tanzer et al.): дать языковой модели
    ТОЛЬКО грамматику и словарь (без обучающего корпуса) и проверить,
    способна ли она компетентно переводить/порождать текст на новом
    языке. Это дёшево и не требует живых учащихся на ранней стадии,
    но требует реального вызова LLM API с валидными учётными данными,
    которых у offline-скрипта нет.

    Контракт для интеграции: функция должна вернуть метрику качества
    (например, chrF между сгенерированным и эталонным текстом) --
    сигнатура ниже уже под это заточена.
    """
    raise NotImplementedError(
        "Требует подключения LLM API (см. README.md, раздел "
        "'Что здесь -- честная заглушка'). Контракт: принимает текст "
        "правил+словаря и тестовые предложения, возвращает dict с "
        "оценкой качества перевода/порождения."
    )
