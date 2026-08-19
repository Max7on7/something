"""
demo.py -- сквозной прогон конвейера на маленьком иллюстративном
примере (условно "восточнославянская группа").

ВАЖНО (см. также README.md):
- Лексика ниже -- четыре реальных, хорошо известных когнатных набора
  (вода/брат/молоко/солнце) для русского, украинского и белорусского,
  в орфографической, не фонетической записи. Это база для демонстрации
  алгоритма, а не лексикографически выверенный источник.
- Категория падежа для белорусского в этом демо задана УСЛОВНО
  (аналитическая стратегия вместо синтетической) -- специально, чтобы
  показать работу OT-модуля на конфликте. Это НЕ утверждение о реальной
  белорусской грамматике: как и у соседей, она синтетическая.
"""

import copy

from conlang_synthesis.lrf import (
    Language, PhonemeInventory, LexicalEntry, Category,
    GrammaticalRule, Strategy,
)
from conlang_synthesis.hierarchy import LanguageNode, converge
from conlang_synthesis.pipeline import synthesize_node
from conlang_synthesis.validation import (
    learning_cost, check_wellformedness, typological_distance, lexical_distance,
)
from conlang_synthesis.output import render_grammar_markdown


def build_toy_languages():
    russian = Language(
        lang_id="ru", name="русский (демо)",
        phonology=PhonemeInventory(
            consonants=set("бвгджзклмнпрстфхцчшщ"),
            vowels=set("аеёиоуыэюя"),
        ),
        rules={
            Category.CASE: GrammaticalRule(
                Category.CASE, Strategy.SYNTHETIC_AFFIX,
                exponents={"nom": "-а", "gen": "-ы", "dat": "-е"},
            ),
        },
        lexicon=[
            LexicalEntry("water", "вода"),
            LexicalEntry("brother", "брат"),
            LexicalEntry("milk", "молоко"),
            LexicalEntry("sun", "солнце"),
        ],
        word_order="SVO",
    )

    ukrainian = Language(
        lang_id="uk", name="украинский (демо)",
        phonology=PhonemeInventory(
            consonants=set("бвгґджзклмнпрстфхцчшщ"),
            vowels=set("аеєиіїоуюя"),
        ),
        rules={
            Category.CASE: GrammaticalRule(
                Category.CASE, Strategy.SYNTHETIC_AFFIX,
                exponents={"nom": "-а", "gen": "-и", "dat": "-і"},
            ),
        },
        lexicon=[
            LexicalEntry("water", "вода"),
            LexicalEntry("brother", "брат"),
            LexicalEntry("milk", "молоко"),
            LexicalEntry("sun", "сонце"),
        ],
        word_order="SVO",
    )

    belarusian = Language(
        lang_id="be", name="белорусский (демо, УСЛОВНАЯ грамматика)",
        phonology=PhonemeInventory(
            consonants=set("бвгджзклмнпрстфхцчшщ"),
            vowels=set("аеёіоуыэюя"),
        ),
        rules={
            # см. предупреждение в шапке файла: это условный пример
            # для демонстрации OT-модуля, не реальная белорусская грамматика
            Category.CASE: GrammaticalRule(
                Category.CASE, Strategy.ANALYTIC_PARTICLE,
                exponents={"nom": "", "gen": "ад", "dat": "да"},
            ),
        },
        lexicon=[
            LexicalEntry("water", "вада"),
            LexicalEntry("brother", "брат"),
            LexicalEntry("milk", "малако"),
            LexicalEntry("sun", "сонца"),
        ],
        word_order="SVO",
    )
    return [russian, ukrainian, belarusian]


def revise_child(child_lang, parent_lang):
    """
    Настоящий, но нарочно небольшой пример пересмотра сверху вниз:
    если порядок слов ребёнка расходится с итоговым синтезированным,
    предлагается привести к общему. Это конкретная, видимая, но
    ЧАСТИЧНАЯ версия "каскадного пересмотра" из раздела 5 -- в полной
    системе пересматриваемых измерений намного больше (морфология,
    отдельные лексемы и т.д.), это лишь одна честно работающая ось.
    """
    revised = copy.deepcopy(child_lang)
    if revised.word_order != parent_lang.word_order:
        revised.word_order = parent_lang.word_order
    return revised


def distance(a, b):
    return 0.5 * typological_distance(a, b) + 0.5 * lexical_distance(a, b)


def main():
    sources = build_toy_languages()

    print("=" * 70)
    print("БЛОКИ 1-4: синтез узла 'восточнославянский (демо)' из трёх детей")
    print("=" * 70)
    synthesized = synthesize_node(sources, "east-slavic-demo", "восточнославянский (демо)")

    print("\nСинтезированная лексика (мажоритарный прототип по выравниванию):")
    for entry in synthesized.lexicon:
        per_lang = {s.lang_id: next(e.form for e in s.lexicon if e.gloss == entry.gloss)
                    for s in sources}
        print(f"  {entry.gloss:8s} {per_lang}  ->  {entry.form}")

    print("\nСинтезированные грамматические правила (OT-победитель):")
    for cat, rule in synthesized.rules.items():
        print(f"  {cat.value}: стратегия = {rule.strategy.value}, показатели = {rule.exponents}")

    print("\n" + "=" * 70)
    print("БЛОК 6: валидация")
    print("=" * 70)
    report = learning_cost(synthesized, sources)
    for lang_id, cost in report.per_source.items():
        print(f"  цена перехода для {lang_id}: {cost:.3f}")
    print(f"  среднее (утилитарный критерий): {report.average:.3f}")
    print(f"  худший случай (максимин): {report.worst_case}")

    problems = check_wellformedness(synthesized)
    print(f"\n  проблемы состоятельности: {problems if problems else 'нет'}")

    print("\n" + "=" * 70)
    print("БЛОК 5: итерация с неподвижной точкой по мини-дереву")
    print("=" * 70)
    root = LanguageNode("east-slavic-demo", synthesized)
    for src in sources:
        root.add_child(LanguageNode(src.lang_id, src))

    def synth_from_children(children):
        return synthesize_node(children, "east-slavic-demo", "восточнославянский (демо)")

    result = converge(root, synth_from_children, revise_child, distance, max_iterations=5)
    print(f"  сошлось: {result['converged']}, итераций: {result['iterations']}")
    for row in result["log"]:
        print(f"   {row}")
    if result["iterations"] <= 1:
        print("  (быстрая сходимость ожидаема: исходные три языка в этом")
        print("   демо уже достаточно близки, а revise_child меняет только")
        print("   порядок слов, который у всех трёх и так совпадает — SVO)")

    print("\n" + "=" * 70)
    print("БЛОК 7: читаемый вывод")
    print("=" * 70)
    doc = render_grammar_markdown(synthesized, sources=[s.name for s in sources])
    print(doc)

    return synthesized, doc


if __name__ == "__main__":
    main()
