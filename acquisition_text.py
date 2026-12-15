"""Redact explicit contacts in marketplace titles without joining unrelated SKU digits."""
import re

EMAIL=re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
# A label or international prefix supplies actual phone context; allow spaces
# and common separators inside that number only. Never count unrelated model
# fragments such as Ryzen7 7700 3080 as a single number.
LABEL=re.compile(r"(?i)(\b(?:tel(?:efon|ephone)?|mobil|mob|kontakt|contact|gsm|whatsapp|viber)\b\s*[:.]?\s*)(?:\+|00)?\d(?:[\s()/.-]*\d){6,14}(?!\d)")
INTERNATIONAL=re.compile(r"(?<![\w+])(?:\+|00)[1-9]\d{0,2}(?:[\s()/.-]*\d){7,12}(?!\d)")
# Conservative recognizable local phone forms. A leading zero and familiar
# grouping distinguish them from most hardware models. Standalone long runs
# are also redacted; ambiguous specifications remain reviewable.
DOMESTIC=re.compile(r"(?<!\w)0\d{1,3}[\s/-]+\d{3,4}[\s/-]+\d{3,4}(?!\w)")
GROUPED_NINE=re.compile(r"(?<!\w)\d{3}[\s-]+\d{3}[\s-]+\d{3}(?!\w)")
LONG=re.compile(r"(?<!\w)\d{9,}(?!\w)")

def redact_title(value):
    value=EMAIL.sub("[redacted]",value)
    value=LABEL.sub(lambda m:m[1]+"[redacted]",value)
    for pattern in (INTERNATIONAL,DOMESTIC,GROUPED_NINE,LONG):
        value=pattern.sub("[redacted]",value)
    return value
