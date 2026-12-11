# -*- coding: utf-8 -*-
"""The sample layout types, same figures as PJ_PhotoApp.

The name is what links a layout (its layout_type) to its frames on the photo
app, so it must stay the short code (2x2v), never a label.
"""

SAMPLE_LAYOUT_TYPES = [
    {
        'name': '2x2v', 'is_cut': False, 'is_landscape': False, 'print_height': 600,
        'print_width': 400, 'actual_height': 660, 'actual_width': 440, 'viewbox_width': 289.13,
        'viewbox_height': 430.87, 'dpi': 600, 'print_top': 5, 'print_left': 7,
        'print_bottom': 4, 'print_right': 5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 17.5, 'y': 8.25, 'width': 125, 'height': 187.5, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 146.5, 'y': 8.25, 'width': 125, 'height': 187.5, 'is_qr': False},
            {'sequence': 3, 'name': 'image', 'x': 17.5, 'y': 199, 'width': 125, 'height': 187.5, 'is_qr': False},
            {'sequence': 4, 'name': 'image', 'x': 146.5, 'y': 199, 'width': 125, 'height': 187.5, 'is_qr': False},
            {'sequence': 5, 'name': 'rect', 'x': 243.22, 'y': 390.73, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '2x2h', 'is_cut': False, 'is_landscape': True, 'print_height': 600,
        'print_width': 400, 'actual_height': 440, 'actual_width': 660, 'viewbox_width': 430.87,
        'viewbox_height': 289.13, 'dpi': 600, 'print_top': 5, 'print_left': 5,
        'print_bottom': 3, 'print_right': 5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 8, 'y': 17.5, 'width': 187.5, 'height': 125, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 198, 'y': 17.5, 'width': 187.5, 'height': 125, 'is_qr': False},
            {'sequence': 3, 'name': 'image', 'x': 8, 'y': 146, 'width': 187.5, 'height': 125, 'is_qr': False},
            {'sequence': 4, 'name': 'image', 'x': 198, 'y': 146, 'width': 187.5, 'height': 125, 'is_qr': False},
            {'sequence': 5, 'name': 'rect', 'x': 395.62, 'y': 244.6, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '1x4h', 'is_cut': True, 'is_landscape': False, 'print_height': 600,
        'print_width': 400, 'actual_height': 660, 'actual_width': 220, 'viewbox_width': 144.57,
        'viewbox_height': 430.87, 'dpi': 600, 'print_top': 5, 'print_left': 8,
        'print_bottom': 5, 'print_right': 5.5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 5, 'y': 4.5, 'width': 135, 'height': 90, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 5, 'y': 99, 'width': 135, 'height': 90, 'is_qr': False},
            {'sequence': 3, 'name': 'image', 'x': 5, 'y': 194.64, 'width': 135, 'height': 90, 'is_qr': False},
            {'sequence': 4, 'name': 'image', 'x': 5, 'y': 289.12, 'width': 135, 'height': 90, 'is_qr': False},
            {'sequence': 5, 'name': 'rect', 'x': 110.55, 'y': 389.76, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '3x1h', 'is_cut': True, 'is_landscape': True, 'print_height': 600,
        'print_width': 400, 'actual_height': 220, 'actual_width': 660, 'viewbox_width': 430.87,
        'viewbox_height': 144.57, 'dpi': 600, 'print_top': 5, 'print_left': 5,
        'print_bottom': 5, 'print_right': 5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 7.5, 'y': 44, 'width': 139.5, 'height': 93, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 145, 'y': 44, 'width': 139.5, 'height': 93, 'is_qr': False},
            {'sequence': 3, 'name': 'image', 'x': 283, 'y': 44, 'width': 139.5, 'height': 93, 'is_qr': False},
            {'sequence': 4, 'name': 'rect', 'x': 394.02, 'y': 8.5, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '2x4h', 'is_cut': False, 'is_landscape': False, 'print_height': 600,
        'print_width': 400, 'actual_height': 660, 'actual_width': 440, 'viewbox_width': 289.13,
        'viewbox_height': 430.87, 'dpi': 600, 'print_top': 5, 'print_left': 7,
        'print_bottom': 4, 'print_right': 5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 5, 'y': 5, 'width': 138, 'height': 92, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 146, 'y': 5, 'width': 138, 'height': 92, 'is_qr': False},
            {'sequence': 3, 'name': 'image', 'x': 5, 'y': 102, 'width': 138, 'height': 92, 'is_qr': False},
            {'sequence': 4, 'name': 'image', 'x': 146, 'y': 102, 'width': 138, 'height': 92, 'is_qr': False},
            {'sequence': 5, 'name': 'image', 'x': 5, 'y': 198.75, 'width': 138, 'height': 92, 'is_qr': False},
            {'sequence': 6, 'name': 'image', 'x': 146, 'y': 198.75, 'width': 138, 'height': 92, 'is_qr': False},
            {'sequence': 7, 'name': 'image', 'x': 5, 'y': 295, 'width': 138, 'height': 92, 'is_qr': False},
            {'sequence': 8, 'name': 'image', 'x': 146, 'y': 295, 'width': 138, 'height': 92, 'is_qr': False},
            {'sequence': 9, 'name': 'rect', 'x': 255.12, 'y': 395.41, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '1vs3h', 'is_cut': False, 'is_landscape': True, 'print_height': 600,
        'print_width': 400, 'actual_height': 440, 'actual_width': 660, 'viewbox_width': 430.87,
        'viewbox_height': 289.13, 'dpi': 600, 'print_top': 5, 'print_left': 5,
        'print_bottom': 3, 'print_right': 5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 8.5, 'y': 18, 'width': 289.13, 'height': 192.76, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 301.25, 'y': 18, 'width': 121.5, 'height': 81, 'is_qr': False},
            {'sequence': 3, 'name': 'image', 'x': 301.25, 'y': 102.5, 'width': 121.5, 'height': 81, 'is_qr': False},
            {'sequence': 4, 'name': 'image', 'x': 301.25, 'y': 187, 'width': 121.5, 'height': 81, 'is_qr': False},
            {'sequence': 5, 'name': 'rect', 'x': 8.5, 'y': 240.24, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '1x1v', 'is_cut': False, 'is_landscape': False, 'print_height': 600,
        'print_width': 400, 'actual_height': 660, 'actual_width': 440, 'viewbox_width': 289.13,
        'viewbox_height': 430.87, 'dpi': 600, 'print_top': 5, 'print_left': 7,
        'print_bottom': 4, 'print_right': 5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 21.5, 'y': 13.5, 'width': 244.97, 'height': 367.45, 'is_qr': False},
            {'sequence': 2, 'name': 'rect', 'x': 238.7, 'y': 391.3, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '1x2v', 'is_cut': True, 'is_landscape': False, 'print_height': 600,
        'print_width': 400, 'actual_height': 660, 'actual_width': 220, 'viewbox_width': 144.57,
        'viewbox_height': 430.87, 'dpi': 600, 'print_top': 5, 'print_left': 8,
        'print_bottom': 5, 'print_right': 5.5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 10.5, 'y': 7.8, 'width': 125, 'height': 187.5, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 10.5, 'y': 201, 'width': 125, 'height': 187.5, 'is_qr': False},
            {'sequence': 3, 'name': 'rect', 'x': 105.71, 'y': 396.18, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '2x3square', 'is_cut': False, 'is_landscape': False, 'print_height': 600,
        'print_width': 400, 'actual_height': 660, 'actual_width': 440, 'viewbox_width': 289.13,
        'viewbox_height': 430.87, 'dpi': 600, 'print_top': 5, 'print_left': 7,
        'print_bottom': 4, 'print_right': 5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 17.7, 'y': 38.2, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 148.2, 'y': 38.2, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 3, 'name': 'image', 'x': 17.7, 'y': 168.1, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 4, 'name': 'image', 'x': 148.2, 'y': 168.1, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 5, 'name': 'image', 'x': 17.7, 'y': 298.1, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 6, 'name': 'image', 'x': 148.2, 'y': 298.1, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 7, 'name': 'rect', 'x': 248.69, 'y': 7.9, 'width': 28.35, 'height': 28.35, 'is_qr': True},
        ],
    },
    {
        'name': '1x3square', 'is_cut': True, 'is_landscape': False, 'print_height': 600,
        'print_width': 400, 'actual_height': 660, 'actual_width': 220, 'viewbox_width': 144.57,
        'viewbox_height': 430.87, 'dpi': 600, 'print_top': 5, 'print_left': 8,
        'print_bottom': 5, 'print_right': 5.5,
        'systems': [
            {'sequence': 1, 'name': 'image', 'x': 9.7, 'y': 38.5, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 2, 'name': 'image', 'x': 9.7, 'y': 168.5, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 3, 'name': 'image', 'x': 9.7, 'y': 298.4, 'width': 125, 'height': 125, 'is_qr': False},
            {'sequence': 4, 'name': 'rect', 'x': 109.19, 'y': 8.13, 'width': 25.17, 'height': 25.17, 'is_qr': True},
        ],
    },
]
