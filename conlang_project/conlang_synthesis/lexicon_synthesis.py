"""
Блок 3a/3b: Синтез лексики -- обнаружение когнатов, извлечение
формы-прототипа, синтез при отсутствии общего корня.

Соответствует разделу 3 документа. Это единственный блок, где
реализован полноценный алгоритм "от и до": фонетическое выравнивание
и мажоритарное извлечение прототипа -- классический (доневронный)
метод исторической компаративистики, тот же принцип, что использует
LingPy (SCA/LexStat), только без статистической проверки значимости
на больших выборках слов, которую делает LexStat.

Для продакшн-масштаба данных -- LingPy напрямую, либо
seq2seq/transformer-модель реконструкции (Meloni et al. 2021 и
последующие работы), обученная на тысячах наборов когнатов; здесь --
прозрачный, детерминированный алгоритм на малых данных, который
проще проверить вручную, а для первого пилота проверяемость важнее
точности "чёрного ящика".
"""

from __future__ import annotations
from dataclasses import dataclass, field
from itertools import combinations
from collections import Counter

# --- Упрощённые звуковые классы (в духе Sound-Class Alignment) ---
# Реальный SCA использует более детальную, эмпирически откалиброванную
# классификацию; здесь -- компактная демонстрационная версия,
# сгруппированная по месту/способу образования.
SOUND_CLASS = {
    "b": "P", "п": "P", "б": "P", "p": "P", "f": "P", "ф": "P",
    "v": "W", "в": "W", "w": "W",
    "m": "M", "м": "M",
    "d": "T", "д": "T", "t": "T", "т": "T",
    "z": "S", "з": "S", "s": "S", "с": "S", "ц": "S", "c": "S",
    "n": "N", "н": "N",
    "l": "L", "л": "L",
    "r": "R", "р": "R",
    "g": "K", "г": "K", "k": "K", "к": "K", "x": "K", "х": "K", "ґ": "K",
    "ш": "C", "ж": "C", "ч": "C", "щ": "C",
    "j": "J", "й": "J", "і": "I", "ї": "J",
    "a": "A", "а": "A",
    "o": "O", "о": "O",
    "u": "U", "у": "U",
    "i": "I", "и": "I", "ы": "I",
    "e": "E", "е": "E", "э": "E", "є": "E", "ё": "O",
    "y": "I", "ю": "U", "я": "A",
}


def sound_class(phoneme: str) -> str:
    return SOUND_CLASS.get(phoneme.lower(), phoneme.lower())


def substitution_cost(a: str, b: str) -> float:
    if a == b:
        return 0.0
    if sound_class(a) == sound_class(b):
        return 0.3          # тот же звуковой класс -- почти "бесплатно"
    return 1.0


GAP_COST = 0.8
_EPS = 1e-6


def align(seq_a: str, seq_b: str):
    """
    Глобальное выравнивание двух строк (алгоритм Нидлмана-Вунша),
    взвешенное по звуковым классам, а не по точному совпадению
    символов. Возвращает (выровненная_a, выровненная_b, итоговая_цена).
    """
    n, m = len(seq_a), len(seq_b)
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i * GAP_COST
    for j in range(1, m + 1):
        dp[0][j] = j * GAP_COST
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sub = dp[i - 1][j - 1] + substitution_cost(seq_a[i - 1], seq_b[j - 1])
            dele = dp[i - 1][j] + GAP_COST
            ins = dp[i][j - 1] + GAP_COST
            dp[i][j] = min(sub, dele, ins)

    i, j = n, m
    out_a, out_b = [], []
    while i > 0 or j > 0:
        if (i > 0 and j > 0 and
                abs(dp[i][j] - (dp[i - 1][j - 1] +
                    substitution_cost(seq_a[i - 1], seq_b[j - 1]))) < _EPS):
            out_a.append(seq_a[i - 1]); out_b.append(seq_b[j - 1])
            i -= 1; j -= 1
        elif i > 0 and abs(dp[i][j] - (dp[i - 1][j] + GAP_COST)) < _EPS:
            out_a.append(seq_a[i - 1]); out_b.append("-")
            i -= 1
        else:
            out_a.append("-"); out_b.append(seq_b[j - 1])
            j -= 1
    out_a.reverse(); out_b.reverse()
    return out_a, out_b, dp[n][m]


def normalized_similarity(seq_a: str, seq_b: str) -> float:
    _, _, cost = align(seq_a, seq_b)
    max_len = max(len(seq_a), len(seq_b), 1)
    return 1.0 - min(cost / max_len, 1.0)


@dataclass
class CognateCluster:
    gloss: str
    forms: dict = field(default_factory=dict)   # lang_id -> форма
    similarity: float = 0.0


def detect_cognates(forms_by_language: dict, threshold: float = 0.4):
    """
    Для одного значения (gloss) и форм из нескольких языков -- решить,
    являются ли они когнатным множеством, по среднему попарному
    сходству выравнивания.
    """
    langs = list(forms_by_language.keys())
    if len(langs) < 2:
        return None
    sims = [
        normalized_similarity(forms_by_language[a], forms_by_language[b])
        for a, b in combinations(langs, 2)
    ]
    avg = sum(sims) / len(sims)
    if avg < threshold:
        return None
    return CognateCluster(gloss="", forms=dict(forms_by_language), similarity=avg)


def extract_prototype(cluster: CognateCluster, weights: dict = None) -> str:
    """
    Извлечение формы-прототипа из когнатного множества -- мажоритарное
    голосование по выровненным позициям, а не механическое усреднение
    и не выбор самой частотной формы целиком.

    weights реализует явный параметр из блока 4: взвешивать по числу
    носителей/размеру корпуса или считать языки равными по умолчанию --
    это осознанный, видимый параметр, а не скрытое допущение.
    """
    langs = list(cluster.forms.keys())
    weights = weights or {l: 1.0 for l in langs}

    # опорная форма -- самая длинная, чтобы не терять материал
    # у более длинных форм при выравнивании к более короткой
    reference_lang = max(langs, key=lambda l: len(cluster.forms[l]))
    reference = cluster.forms[reference_lang]

    votes = [Counter() for _ in reference]
    for lang in langs:
        aligned_ref, aligned_form, _ = align(reference, cluster.forms[lang])
        pos = -1
        for ref_ph, form_ph in zip(aligned_ref, aligned_form):
            if ref_ph != "-":
                pos += 1
            if ref_ph != "-" and form_ph != "-":
                votes[pos][form_ph] += weights.get(lang, 1.0)

    prototype_chars = []
    for pos, counter in enumerate(votes):
        if counter:
            prototype_chars.append(counter.most_common(1)[0][0])
        else:
            prototype_chars.append(reference[pos])
    return "".join(prototype_chars)


@dataclass
class CoinageResult:
    form: str
    method: str


def synthesize_missing_lexeme(
    gloss: str,
    available_roots: dict,
    international_form: str = None,
) -> CoinageResult:
    """
    Приоритетная цепочка из раздела 3b:
      1) сложение из уже принятых корней,
      2) заимствование интернациональной формы,
      3) алгоритмическая чеканка -- крайний случай.
    """
    parts = gloss.split("+")
    if len(parts) > 1 and all(p in available_roots for p in parts):
        compound = "".join(available_roots[p] for p in parts)
        return CoinageResult(compound, "compound")

    if international_form:
        return CoinageResult(international_form, "borrowing")

    # чеканка: ЗАГЛУШКА. Настоящая чеканка требует модели фонотактики
    # целевого языка (какие слоги/сочетания вообще допустимы) --
    # здесь просто детерминированный плейсхолдер на основе хэша.
    import hashlib
    h = hashlib.sha256(gloss.encode()).hexdigest()
    coined = "".join(c for c in h if c.isalpha())[:5]
    return CoinageResult(coined, "coinage (placeholder -- needs real phonotactic model)")
