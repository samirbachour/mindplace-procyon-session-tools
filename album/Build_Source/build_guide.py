#!/usr/bin/env python3
"""Build the two-sided Procyon guide from the generated album manifest.

All session numbers, names, times, frequencies and plots come from that
manifest. The script does not infer new session programming.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / 'Manifest.json'
DEFAULT_OUTPUT = ROOT / 'Procyon_48_Session_Short_Ramp_Guide.pdf'
W, H = letter
MARGIN = 28
RIGHT = W - MARGIN
WIDTH = RIGHT - MARGIN
INK = colors.HexColor('#15212B')
MUTED = colors.HexColor('#3E4B55')
RULE = colors.HexColor('#B9C1C7')
ACCENT = colors.HexColor('#345D72')


def setup_fonts():
    base = Path(os.environ.get('PROCYON_FONT_DIR', '/usr/share/fonts/truetype/dejavu'))
    for name, filename in [('Guide','DejaVuSans.ttf'),
                           ('GuideBold','DejaVuSans-Bold.ttf')]:
        pdfmetrics.registerFont(TTFont(name, str(base / filename)))


def time_text(seconds: float) -> str:
    """Minutes and seconds, preserving the source's tenth-second resolution."""
    tenth = round(float(seconds) * 10)
    minutes, rem = divmod(tenth, 600)
    sec, dec = divmod(rem, 10)
    return f'{minutes:02d}:{sec:02d}' + (f'.{dec}' if dec else '')


def hz_text(value: float) -> str:
    return f'{float(value):.2f}'.rstrip('0').rstrip('.')


def text(c, x, y, value, size=8.5, bold=False, color=INK):
    c.setFillColor(color)
    c.setFont('GuideBold' if bold else 'Guide', size)
    c.drawString(x, y, str(value))


def right_text(c, x, y, value, size=8.5, bold=False, color=INK):
    c.setFillColor(color)
    c.setFont('GuideBold' if bold else 'Guide', size)
    c.drawRightString(x, y, str(value))


def line(c, y, x1=MARGIN, x2=RIGHT, weight=.4):
    c.setStrokeColor(RULE)
    c.setLineWidth(weight)
    c.line(x1, y, x2, y)


def wrap(value: str, width: float, size: float, font='Guide'):
    words = value.split()
    lines, row = [], ''
    for word in words:
        candidate = f'{row} {word}'.strip()
        if row and pdfmetrics.stringWidth(candidate, font, size) > width:
            lines.append(row)
            row = word
        else:
            row = candidate
    if row:
        lines.append(row)
    return lines


def profile_name(session):
    value = session.get('profileName', session['name'])
    value = value.replace('\\"', '"')
    for suffix in [' - Sine', ' - Square']:
        if value.endswith(suffix):
            value = value[:-len(suffix)]
    return value


def duration_text(session):
    minutes = session['durationSeconds'] / 60
    return f'{minutes:g} min'


def transition_label(item):
    return (f"{time_text(item['startSeconds'])}-{time_text(item['endSeconds'])}  "
            f"{hz_text(item['startHz'])}→{hz_text(item['endHz'])}")


def sparkline(c, session, x, y, width=86, height=13):
    timeline = session['timeline']
    points = []
    for part in timeline:
        points.extend([(float(part['startSeconds']), float(part['startHz'])),
                       (float(part['endSeconds']), float(part['endHz']))])
    minimum = min(v for _, v in points)
    maximum = max(v for _, v in points)
    span = maximum - minimum
    duration = session['durationSeconds']
    c.setLineWidth(.3)
    c.setStrokeColor(RULE)
    c.line(x, y, x + width, y)
    c.setLineWidth(.85)
    c.setStrokeColor(ACCENT)
    p = c.beginPath()
    for index, (seconds, frequency) in enumerate(points):
        px = x + seconds / duration * width
        py = y + (frequency - minimum) / span * height if span else y + height / 2
        (p.moveTo if index == 0 else p.lineTo)(px, py)
    c.drawPath(p)


def draw_header(c, page):
    text(c, MARGIN, H - 39, 'PROCYON', 19, True)
    text(c, MARGIN + 109, H - 38, '48-session guide', 14, True)
    right_text(c, RIGHT, H - 36, f'{page} / 2', 9, True, MUTED)
    text(c, MARGIN, H - 57, '30-second frequency transitions • Flat-frequency sessions', 9.3, False, ACCENT)
    right_text(c, RIGHT, H - 57, '29 NOV 2026', 8.5, False, MUTED)
    line(c, H - 66, weight=.65)
    text(c, MARGIN, H - 81, 'Sine / Square:', 8.7, True)
    text(c, MARGIN + 75, H - 81, 'first number = sine pulses; second number = square pulses.', 8.7)
    text(c, MARGIN, H - 95, 'Times are elapsed mm:ss. Each listed ramp lasts 30 seconds; then hold its final Hz.', 8.5)
    text(c, MARGIN, H - 108, 'Hold until the next ramp or session end. Curves show each program’s frequency shape.', 8.5)
    return H - 126


def draw_footer(c, page):
    line(c, 48, weight=.5)
    text(c, MARGIN, 34, '000 = built-in random session; it is not one of these 48 programs.', 8.1, False, MUTED)
    right_text(c, RIGHT, 34, f'Page {page} of 2', 8.1, False, MUTED)
    text(c, MARGIN, 21, 'US Letter • Print both sides at actual size • Flip on the long edge', 8.1, False, MUTED)


def row_height(session, line_height=10.8):
    count = len(session['frequencyTransitions'])
    # A two-line minimum keeps the miniature curve clear of the lower rule.
    return 23 + max(2, math.ceil(count / 3)) * line_height


def draw_profile(c, sine, square, y):
    """A paired profile with an exact three-column transition schedule."""
    h = row_height(sine)
    title = profile_name(sine)
    title_size = 9.25
    while pdfmetrics.stringWidth(title, 'GuideBold', title_size) > 330 and title_size > 8.5:
        title_size -= .05
    if pdfmetrics.stringWidth(title, 'GuideBold', title_size) > 330:
        raise ValueError(f'Profile title is too wide: {title}')
    text(c, MARGIN, y - 10, f"{sine['consoleNumber']:03d} / {square['consoleNumber']:03d}", 9.4, True)
    text(c, MARGIN + 64, y - 10, title, title_size, True)
    # The compact curve sits below the paired numbers, beside the schedule.
    right_text(c, RIGHT, y - 10, duration_text(sine) + ' • ' + sine['color'], 8.3, False, MUTED)
    sparkline(c, sine, MARGIN, y - 33, width=50, height=13)
    entries = sine['frequencyTransitions']
    if not entries:
        text(c, MARGIN + 64, y - 25, f"Hold {hz_text(sine['timeline'][0]['startHz'])} Hz throughout.", 8.5)
    else:
        col_width = (WIDTH - 64) / 3
        for i, change in enumerate(entries):
            # Reserve the left column beneath the console numbers for the plot.
            label = transition_label(change)
            if pdfmetrics.stringWidth(label, 'Guide', 8.45) > col_width - 9:
                raise ValueError(f'Transition label does not fit: {label}')
            text(c, MARGIN + 64 + (i % 3) * col_width, y - 25 - (i // 3) * 10.8, label, 8.45)
    line(c, y - h + 6, weight=.35)
    return y - h


def draw_flat_table(c, sessions, y):
    y -= 9
    text(c, MARGIN, y, 'FLAT SESSIONS', 11, True)
    text(c, MARGIN + 116, y, 'Fixed frequency and levels from start to finish; no ramps or fades.', 8.4)
    y -= 20
    headings = [(MARGIN, 'Sine'), (MARGIN + 55, 'Square'), (MARGIN + 116, 'Pulse rate'),
                (MARGIN + 220, 'Duration'), (MARGIN + 320, 'Color'), (MARGIN + 401, 'Time range')]
    for x, label in headings:
        text(c, x, y, label, 8.5, True, MUTED)
    line(c, y - 6)
    for sine, square in zip(sessions[::2], sessions[1::2]):
        y -= 24
        values = [f"{sine['consoleNumber']:03d}", f"{square['consoleNumber']:03d}",
                  f"{hz_text(sine['frequencyHz'])} Hz", duration_text(sine), sine['color'],
                  f"00:00-{time_text(sine['durationSeconds'])}"]
        for (x, _), value in zip(headings, values):
            text(c, x, y, value, 9, bold=x < MARGIN + 116)
        line(c, y - 8, weight=.3)
    return y - 22


def draw_settings(c, y):
    y -= 4
    text(c, MARGIN, y, 'COMMON SETTINGS', 9.4, True)
    y -= 15
    settings = [
        'Both ears: the same 180 Hz tone, pulsing together at the listed frequency.',
        '001-040: sound and light fade in during the first 5 seconds and out during the last 5 seconds.',
        'Programmed peak sound and dominant light channel: 255. Use the unit’s physical controls to adjust.',
        'Sine and square describe the pulse envelope. The underlying audio tone remains a sine wave.',
    ]
    for value in settings:
        for row in wrap(value, WIDTH, 8.3):
            text(c, MARGIN, y, row, 8.3)
            y -= 11.5
    return y


def validate_manifest(manifest):
    sessions = sorted(manifest['sessions'], key=lambda s: s['consoleNumber'])
    assert [s['consoleNumber'] for s in sessions] == list(range(1,49))
    for s in sessions:
        assert abs(s['timeline'][0]['startSeconds']) < .01
        assert abs(s['timeline'][-1]['endSeconds'] - s['durationSeconds']) < .01
    for i in range(20):
        a,b = sessions[i],sessions[i+20]
        assert a['durationSeconds'] == b['durationSeconds']
        assert a['frequencyTransitions'] == b['frequencyTransitions']
        assert a['color'] == b['color']
        assert a['waveform'].lower() == 'sine' and b['waveform'].lower() == 'square'
        for t in a['frequencyTransitions']:
            assert abs(t['endSeconds'] - t['startSeconds'] - 30) < .01
    for s, expected_hz, expected_seconds in zip(sessions[40:], [7.83,7.83,2,2,4,4,1,1], [1800,1800,3600,3600,3600,3600,3600,3600]):
        assert s['flat'] and s['frequencyHz'] == expected_hz and s['durationSeconds'] == expected_seconds
        assert not s['frequencyTransitions']
    return sessions


def build(manifest_path, output):
    setup_fonts()
    manifest = json.loads(manifest_path.read_text())
    sessions = validate_manifest(manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output), pagesize=letter, pageCompression=1)
    c.setTitle('Procyon 48-Session Short Ramp Guide')
    c.setAuthor('Samir - Procyon session project')
    c.setSubject('Exact programmed frequencies, timing, and console numbers for the 48-session album')
    y = draw_header(c, 1)
    text(c, MARGIN, y, 'NUMBERS', 8.3, True, MUTED)
    text(c, MARGIN + 64, y, 'PROGRAM', 8.3, True, MUTED)
    y -= 13
    for i in range(12):
        y = draw_profile(c, sessions[i], sessions[i+20], y)
    if y < 70:
        raise ValueError(f'Page 1 overflows at y={y}')
    text(c, MARGIN, y-9, 'All ramp entries show time range first, then start Hz → end Hz.', 8.1, False, MUTED)
    draw_footer(c,1)
    c.showPage()

    y = draw_header(c, 2)
    text(c, MARGIN, y, 'NUMBERS', 8.3, True, MUTED)
    text(c, MARGIN + 64, y, 'PROGRAM', 8.3, True, MUTED)
    y -= 13
    for i in range(12,20):
        y = draw_profile(c, sessions[i], sessions[i+20], y)
    y = draw_flat_table(c, sessions[40:], y)
    y = draw_settings(c, y)
    if y < 60:
        raise ValueError(f'Page 2 overflows at y={y}')
    draw_footer(c,2)
    c.save()
    reader = PdfReader(output)
    assert len(reader.pages) == 2
    extracted = '\n'.join(p.extract_text() for p in reader.pages)
    for s in sessions:
        assert f"{s['consoleNumber']:03d}" in extracted
    assert all(tuple(float(v) for v in p.mediabox) == (0.,0.,612.,792.) for p in reader.pages)
    check = {'pdf':str(output),'manifest':str(manifest_path),'pages':2,
             'page_size':'US Letter','all_48_console_numbers_present':True,
             'main_profiles':20,'flat_pairs':4,'page_2_content_bottom':y}
    (output.parent / 'Procyon_48_Guide_Validation.json').write_text(json.dumps(check,indent=2))
    print(json.dumps(check,indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest',type=Path,default=DEFAULT_MANIFEST)
    parser.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build(args.manifest,args.output)
