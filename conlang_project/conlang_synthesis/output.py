"""
Блок 7: Вывод -- генерация читаемого описания.

Чистая сериализация уже зафиксированного формального представления
в текст. Никакой "генерации содержания" здесь нет и не должно быть --
это осознанное решение (см. раздел 7 документа): придумывание правил
и их пересказ человеку -- разные по рискам шаги. Здесь -- только
пересказ уже принятых решений.
"""

from __future__ import annotations


def render_grammar_markdown(lang, sources: list = None) -> str:
    lines = [f"# Грамматика: {lang.name}", ""]
    if sources:
        lines.append(f"*Синтезировано из: {', '.join(sources)}. Версия {lang.version}.*")
        lines.append("")

    lines.append("## Фонология")
    lines.append(f"- Согласные: {', '.join(sorted(lang.phonology.consonants))}")
    lines.append(f"- Гласные: {', '.join(sorted(lang.phonology.vowels))}")
    lines.append("")

    lines.append("## Морфология")
    if not lang.rules:
        lines.append("*(правила не заданы)*")
    for cat, rule in lang.rules.items():
        lines.append(f"### {cat.value}")
        lines.append(f"Стратегия выражения: **{rule.strategy.value}**")
        if rule.exponents:
            lines.append("")
            lines.append("| значение | показатель |")
            lines.append("|---|---|")
            for value, exponent in rule.exponents.items():
                shown = exponent if exponent else "*(нулевой показатель)*"
                lines.append(f"| {value} | {shown} |")
        lines.append("")

    lines.append("## Синтаксис")
    lines.append(f"Базовый порядок слов: **{lang.word_order}**")
    lines.append("")

    lines.append("## Словарь")
    lines.append("| значение | форма | часть речи |")
    lines.append("|---|---|---|")
    for entry in sorted(lang.lexicon, key=lambda e: e.gloss):
        lines.append(f"| {entry.gloss} | {entry.form} | {entry.pos} |")

    return "\n".join(lines)
