# -*- coding: utf-8 -*-
"""Reads and writes layout template files.

The format is the one isd_layout_builder exports, as JSON
({"success": true, "total": n, "data": [layout, ...]}) or as the metadata of
its SVG. PJ_PhotoApp reads and writes the same files.
"""

import html
import json
import re
from fractions import Fraction

# The photo app prints every layout on the same 4x6 sheet; isd_layout_builder
# gives the size of the layout itself instead, so it is not imported
PAPER_WIDTH = 400
PAPER_HEIGHT = 600
DEFAULT_DPI = 600

# What isd_layout_builder derives from the viewBox, for files that carry the
# viewBox only (the SVG metadata)
VIEWBOX_TO_PRINT = {144.57: 200, 289.13: 400, 430.87: 600}
VIEWBOX_TO_ACTUAL = {144.57: 220, 289.13: 440, 430.87: 660}
# (print width, print height) -> (top, left, bottom, right) in mm
MARGIN_MAP = {
    (600, 400): (5, 5, 3, 5),
    (400, 600): (5, 7, 4, 5),
    (600, 200): (5, 5, 5, 5),
    (200, 600): (5, 8, 5, 5.5),
}
DEFAULT_MARGIN = (5, 5, 5, 5)
RATIO_TOLERANCE = 0.02

SVG_METADATA_RE = re.compile(
    r"<metadata\b[^>]*\bid=[\"']isd-layout[\"'][^>]*>(.*?)</metadata>",
    re.DOTALL | re.IGNORECASE,
)


class LayoutFileError(ValueError):
    """The file is not a layout export, or a layout in it cannot be printed."""


def _lookup(table, value):
    """table[value], allowing for rounding of the viewBox."""
    for key, result in table.items():
        if abs(key - value) < 0.05:
            return result
    return None


def paper_size_of(viewbox_width, viewbox_height):
    """4x6 / 6x4 sheet, or 2x6 / 6x2 strip, from the viewBox."""
    short = min(viewbox_width, viewbox_height)
    long = max(viewbox_width, viewbox_height)
    strip = long > 0 and short / long < 0.4
    if viewbox_width < viewbox_height:
        return '2x6' if strip else '4x6'
    return '6x2' if strip else '6x4'


def frame_ratio_of(systems):
    """Width:height of the photo frames as small whole numbers: '3:2'."""
    for frame in systems:
        if frame['is_qr'] or frame['width'] <= 0 or frame['height'] <= 0:
            continue
        ratio = Fraction(
            frame['width'] / frame['height']).limit_denominator(10)
        return f'{ratio.numerator}:{ratio.denominator}'
    return None


def parse_ratio(text):
    """(width, height) of '3:2', None when it is not a ratio."""
    match = re.fullmatch(
        r'\s*(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)\s*', text or '')
    if not match:
        return None
    width, height = float(match.group(1)), float(match.group(2))
    return (width, height) if width > 0 and height > 0 else None


def frame_type_of(ratio):
    """3_2 (horizontal) / 2_3 (vertical) / 1_1 from '4:3'."""
    width, height = parse_ratio(ratio)
    value = width / height
    if abs(value - 1) < RATIO_TOLERANCE:
        return '1_1'
    return '3_2' if value > 1 else '2_3'


def check_printable(systems):
    """The layout must be one the photo app can print.

    It takes the number of photos as the number of frames minus one (the QR),
    and crops all photos to one ratio.
    """
    images = [s for s in systems if not s['is_qr']]
    qr_count = len(systems) - len(images)
    if qr_count != 1:
        raise LayoutFileError(f'cần đúng 1 khung QR, đang có {qr_count}')
    if not images:
        raise LayoutFileError('cần ít nhất 1 khung ảnh')
    if any(s['width'] <= 0 or s['height'] <= 0 for s in systems):
        raise LayoutFileError('khung có chiều rộng/cao <= 0')
    ratios = [s['width'] / s['height'] for s in images]
    if max(ratios) / min(ratios) > 1 + RATIO_TOLERANCE:
        sizes = ', '.join(f"{s['width']:g}x{s['height']:g}" for s in images)
        raise LayoutFileError(
            'các khung ảnh phải cùng tỉ lệ (máy crop mọi ảnh như nhau): '
            f'{sizes}')


def _number(raw, key, default=None, required=False):
    value = raw.get(key)
    if value is None or value == '':
        if required:
            raise LayoutFileError(f"thiếu trường '{key}'")
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        raise LayoutFileError(f"trường '{key}' không phải là số")


def _system(raw):
    if not isinstance(raw, dict):
        raise LayoutFileError('danh sách khung không hợp lệ')
    # The SVG metadata calls it 'type'
    kind = raw.get('frame_type', raw.get('type'))
    is_qr = raw.get('is_qr')
    if is_qr is None:
        is_qr = kind == 'qr'
    return {
        'sequence': int(_number(raw, 'no', required=True)),
        'name': 'rect' if is_qr else 'image',
        'x': _number(raw, 'x', required=True),
        'y': _number(raw, 'y', required=True),
        'width': _number(raw, 'width', required=True),
        'height': _number(raw, 'height', required=True),
        'is_qr': bool(is_qr),
    }


def _layout(raw):
    """One layout of the file as values of isd.photobooth.layout.system.type."""
    if not isinstance(raw, dict):
        raise LayoutFileError('không đúng định dạng layout')
    name = str(raw.get('name') or '').strip()
    if not name:
        raise LayoutFileError("thiếu trường 'name'")
    vbw = _number(raw, 'view_box_width', required=True)
    vbh = _number(raw, 'view_box_height', required=True)
    actual_w = _number(raw, 'actual_width') or _lookup(VIEWBOX_TO_ACTUAL, vbw)
    actual_h = _number(raw, 'actual_height') or _lookup(VIEWBOX_TO_ACTUAL, vbh)
    if not actual_w or not actual_h:
        raise LayoutFileError(
            f'thiếu actual_width/actual_height và viewBox {vbw:g} x {vbh:g} '
            'không nằm trong 144.57 / 289.13 / 430.87')

    frames = raw.get('systems')
    if frames is None:
        # The SVG metadata calls them 'frames'
        frames = raw.get('frames')
    systems = [_system(s) for s in frames or []]
    check_printable(systems)

    top, left, bottom, right = MARGIN_MAP.get(
        (_lookup(VIEWBOX_TO_PRINT, vbw), _lookup(VIEWBOX_TO_PRINT, vbh)),
        DEFAULT_MARGIN)
    is_cut = raw.get('is_cutted')
    is_landscape = raw.get('is_landscape')
    return {
        'name': name,
        'is_cut': (
            min(actual_w, actual_h) <= 220 if is_cut is None else bool(is_cut)),
        'is_landscape': vbw > vbh if is_landscape is None else bool(is_landscape),
        'print_width': PAPER_WIDTH,
        'print_height': PAPER_HEIGHT,
        'actual_width': actual_w,
        'actual_height': actual_h,
        'viewbox_width': vbw,
        'viewbox_height': vbh,
        'dpi': int(_number(raw, 'dpi') or DEFAULT_DPI),
        'print_top': _number(raw, 'print_top', top),
        'print_left': _number(raw, 'print_left', left),
        'print_bottom': _number(raw, 'print_bottom', bottom),
        'print_right': _number(raw, 'print_right', right),
        'systems': systems,
    }


def read_layout_file(filename, content):
    """The layouts of one file, JSON export or SVG.

    Raises LayoutFileError, with the file and the layout at fault.
    """
    try:
        text = content.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise LayoutFileError(f'{filename}: không phải file văn bản UTF-8')

    if filename.lower().endswith('.svg') or text.lstrip().startswith('<'):
        match = SVG_METADATA_RE.search(text)
        if not match:
            raise LayoutFileError(
                f'{filename}: file SVG không có metadata isd-layout '
                '(cần SVG xuất từ isd_layout_builder)')
        text = html.unescape(match.group(1))

    try:
        data = json.loads(text)
    except ValueError:
        raise LayoutFileError(f'{filename}: nội dung không phải JSON hợp lệ')
    if isinstance(data, dict) and 'data' in data:
        data = data['data']
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not data:
        raise LayoutFileError(
            f'{filename}: không đúng định dạng, cần danh sách layout')

    layouts = []
    for index, raw in enumerate(data, start=1):
        label = (raw.get('name') if isinstance(raw, dict) else None) or index
        try:
            layouts.append(_layout(raw))
        except LayoutFileError as error:
            raise LayoutFileError(f'{filename}: layout {label}: {error}')
    return layouts


def to_file_dict(layout):
    """A layout (same values as read_layout_file gives) for the export."""
    systems = sorted(layout['systems'], key=lambda s: s['sequence'])
    ratio = frame_ratio_of(systems)
    width, height = parse_ratio(ratio) or (None, None)
    return {
        'name': layout['name'],
        'view_box_width': f"{layout['viewbox_width']:g}",
        'view_box_height': f"{layout['viewbox_height']:g}",
        'frame_count': sum(1 for s in systems if not s['is_qr']),
        'frame_ratio': {'width': width, 'height': height} if ratio else None,
        'paper_size': paper_size_of(
            layout['viewbox_width'], layout['viewbox_height']),
        'dpi': layout['dpi'],
        'print_width': layout['print_width'],
        'print_height': layout['print_height'],
        'actual_width': layout['actual_width'],
        'actual_height': layout['actual_height'],
        'is_cutted': layout['is_cut'],
        'is_landscape': layout['is_landscape'],
        'print_top': layout['print_top'],
        'print_left': layout['print_left'],
        'print_bottom': layout['print_bottom'],
        'print_right': layout['print_right'],
        'systems': [{
            'no': s['sequence'],
            'frame_type': 'qr' if s['is_qr'] else 'image',
            'x': s['x'],
            'y': s['y'],
            'width': s['width'],
            'height': s['height'],
            'is_qr': s['is_qr'],
        } for s in systems],
    }
