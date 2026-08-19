"""
Сборка блоков 1-4 в единый синтез одного узла дерева из его
языков-детей. Это тот код, который hierarchy.converge() вызывает
на каждой итерации как synthesize_from_children.
"""

from __future__ import annotations

from .lrf import Language, PhonemeInventory, LexicalEntry, GrammaticalRule
from .lexicon_synthesis import detect_cognates, extract_prototype
from .grammar_synthesis import (
    GEN, EVAL,
    make_faith_existing, make_max_commonality, make_min_complexity,
)


def synthesize_lexicon(sources: list, weights: dict = None) -> list:
    """Блок 3 применительно ко всем glosses, встречающимся у детей."""
    glosses = set()
    for src in sources:
        glosses.update(e.gloss for e in src.lexicon)

    synthesized = []
    for gloss in sorted(glosses):
        forms = {}
        for src in sources:
            for entry in src.lexicon:
                if entry.gloss == gloss:
                    forms[src.lang_id] = entry.form
                    break
        if len(forms) < 2:
            continue
        cluster = detect_cognates(forms, threshold=0.3)
        if cluster:
            cluster.gloss = gloss
            prototype = extract_prototype(cluster, weights)
            synthesized.append(
                LexicalEntry(gloss=gloss, form=prototype, cognate_class=gloss)
            )
        # если cluster is None -- формы признаны не-когнатными;
        # в полной системе здесь должен вызываться
        # lexicon_synthesis.synthesize_missing_lexeme(...) (блок 3b)
    return synthesized


def synthesize_grammar_rule(category, sources: list):
    """
    Блок 4 применительно к одной категории: собрать кандидатов-стратегий
    у исходных языков (GEN), оценить через ранжированные ограничения (EVAL).
    """
    candidates_raw = [
        src.rules[category].strategy for src in sources if category in src.rules
    ]
    if not candidates_raw:
        return None
    candidates = GEN(candidates_raw)
    n = len(sources)

    def supports(strategy):
        return sum(
            1 for src in sources
            if category in src.rules and src.rules[category].strategy == strategy
        )

    constraints = [
        make_faith_existing(lambda s: supports(s) > 0),
        make_max_commonality(supports, n),
        make_min_complexity(lambda s: 1),   # см. docstring в grammar_synthesis.py
    ]
    winner, trace = EVAL(candidates, constraints)

    # показатели (exponents) наследуются от исходного языка, реально
    # использующего выигравшую стратегию; в полной системе для каждого
    # ЗНАЧЕНИЯ категории это отдельный вызов блока 3a, а не заимствование
    # целиком у одного языка
    best_source = next(
        (src for src in sources
         if category in src.rules and src.rules[category].strategy == winner),
        None,
    )
    exponents = best_source.rules[category].exponents if best_source else {}
    return GrammaticalRule(category=category, strategy=winner, exponents=exponents), trace


def synthesize_node(sources: list, node_id: str, name: str, weights: dict = None) -> Language:
    """Полный синтез узла дерева из его языков-детей (блоки 1-4 вместе)."""
    consonants, vowels = set(), set()
    for src in sources:
        consonants |= src.phonology.consonants
        vowels |= src.phonology.vowels

    lexicon = synthesize_lexicon(sources, weights)

    all_categories = set()
    for src in sources:
        all_categories |= set(src.rules)

    rules = {}
    for cat in all_categories:
        result = synthesize_grammar_rule(cat, sources)
        if result:
            rule, _trace = result
            rules[cat] = rule

    word_orders = [s.word_order for s in sources]
    dominant_order = max(set(word_orders), key=word_orders.count)

    return Language(
        lang_id=node_id,
        name=name,
        phonology=PhonemeInventory(consonants=consonants, vowels=vowels),
        rules=rules,
        lexicon=lexicon,
        word_order=dominant_order,
    )
