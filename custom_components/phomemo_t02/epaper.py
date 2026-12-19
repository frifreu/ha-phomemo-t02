"""Kalenderseite als Bild für E-Paper-Anzeigen (z. B. CrowPanel 5,79" im Hochformat 272 x 792)."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from PIL import Image, ImageDraw

from .render import MONATE, WOCHENTAGE, _entries, _font, _short

MARGIN = 10


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=font) <= width:
            current = candidate
            continue
        if current:
            lines.append(current)
        while draw.textlength(word, font=font) > width and len(word) > 1:  # überlange Wörter
            cut = len(word)
            while cut > 1 and draw.textlength(word[:cut], font=font) > width:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        current = word
    if current:
        lines.append(current)
    return lines or [""]


def render_epaper(
    day: date,
    calendars: dict[str, tuple[str, list[dict]]],
    preview: dict[str, tuple[str, list[dict]]] | None,
    *,
    tz=None,
    preview_days: int = 1,
    show_location: bool = True,
    updated: datetime | None = None,
    width: int = 272,
    height: int = 792,
    scale: float = 1.0,
    upcoming: dict[str, tuple[str, list[dict]]] | None = None,
) -> Image.Image:
    """Zeichnet Heute, Morgen (preview) und Demnächst (upcoming, ab übermorgen).

    Was bei Heute/Morgen nicht passt, wird als „+n weitere“ gezählt; „Demnächst“ füllt
    nur den restlichen Platz und wird einfach abgeschnitten.
    """
    f_day = _font(round(30 * scale), True)
    f_date = _font(round(17 * scale))
    f_bar = _font(round(16 * scale), True)
    f_time = _font(round(15 * scale), True)
    f_title = _font(round(19 * scale))
    f_title_b = _font(round(19 * scale), True)
    f_small = _font(round(14 * scale))
    gap = round(8 * scale)
    inner = width - 2 * MARGIN

    img = Image.new("1", (width, height), 1)
    d = ImageDraw.Draw(img)

    # Kopf
    y = MARGIN
    d.text((MARGIN, y), WOCHENTAGE[day.weekday()], font=f_day, fill=0)
    y += round(36 * scale)
    d.text((MARGIN, y), f"{day.day}. {MONATE[day.month - 1]} {day.year}", font=f_date, fill=0)
    if updated:
        d.text((width - MARGIN, y), f"{updated:%H:%M}", font=f_small, fill=0, anchor="ra")
    y += round(30 * scale)

    # Ohne Kalendernamen in Klammern: auf dem Display zählt jede Zeile
    sections = [("Heute", _entries(day, calendars, show_location, False, tz), True)]
    if preview:
        first = day + timedelta(days=1)
        title = f"Morgen · {_short(first)}" if preview_days == 1 else "Demnächst"
        sections.append((title, _entries(first, preview, False, False, tz, always_date=preview_days > 1), True))
    if upcoming:
        later = day + timedelta(days=1 + preview_days)
        sections.append(("Demnächst", _entries(later, upcoming, False, False, tz, always_date=True), False))

    footer = round(30 * scale)
    hidden = 0
    for title, entries, count_hidden in sections:
        bar_h = round(24 * scale)
        min_entry = round(42 * scale)  # Balken nur, wenn noch mind. ein Termin passt
        if y + bar_h + gap + (min_entry if entries and not count_hidden else 0) > height - footer:
            hidden += len(entries) if count_hidden else 0
            continue
        d.rectangle((MARGIN, y, width - MARGIN, y + bar_h), fill=0)
        d.text((MARGIN + 8, y + bar_h // 2), title, font=f_bar, fill=1, anchor="lm")
        y += bar_h + gap
        if not entries:
            d.text((MARGIN, y), "Keine Termine", font=f_small, fill=0)
            y += round(18 * scale) + gap
            continue
        for _, when, text, extra in entries:
            block: list[tuple[str, object, int]] = []
            when = when.replace("ganztägig", "").strip()  # ganztägig: keine Zeitzeile
            if when:
                block.append((when, f_time, round(19 * scale)))
            font = f_title_b if "★" in text[:12] else f_title  # Geburtstage fett
            for line in _wrap(d, text, font, inner):
                block.append((line, font, round(23 * scale)))
            if extra:
                for line in _wrap(d, extra.strip(), f_small, inner):
                    block.append((line, f_small, round(18 * scale)))
            need = sum(h for *_, h in block)
            if y + need > height - footer:
                if count_hidden:
                    hidden += 1
                    continue
                break  # Demnächst: Platz ist voll
            for line, font_, h in block:
                d.text((MARGIN, y), line, font=font_, fill=0)
                y += h
            y += gap
        y += round(4 * scale)

    if hidden:
        d.text((MARGIN, height - footer + 4), f"+{hidden} weitere", font=f_small, fill=0)
    d.line((MARGIN, height - 8, width - MARGIN, height - 8), fill=0, width=1)
    return img
