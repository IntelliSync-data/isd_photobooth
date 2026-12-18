# -*- coding: utf-8 -*-
"""Test data for shooting on the photo app.

A booth with the code TEST_CODE, every layout template with a frame per theme
(pictures drawn here, transparent where the photos go), and 100% promo codes.
Everything is named [TEST] or isdtest_ so it can be deleted again.
"""
import base64
import io
from datetime import date, timedelta

from PIL import Image, ImageDraw, ImageFont

from odoo.tools.misc import file_path

TEST_CODE = 'ISDTEST01'
PREFIX = '[TEST] '
PRICE = 60000            # for 2 prints
THEMES = [               # name, frame colour, second colour
    ('Hồng pastel', (247, 198, 217), (255, 240, 245)),
    ('Xanh biển', (120, 180, 230), (225, 240, 252)),
    ('Đen sang', (40, 40, 48), (90, 90, 105)),
]
SCALE = 4                # picture pixels per viewbox unit
PROMO_CODES = ['TEST%03d' % n for n in range(1, 21)]

# Screens of the photo app in use (K-Click), public on S3
SCREEN_BASE_URL = 'https://s3-sgn10.fptcloud.com/photoapp-prod2/media/png/'
SCREENS = {
    'bg_main': 'trang-chu_f5867734.png',
    'bg_layout': 'chon-bo-cuc-bg_fa400a1b.png',
    'bg_theme': 'chon-chu-de-bg_25cbf420.png',
    'bg_payment': 'thanh-toan-2_8ccb1535.png',
    'bg_camera_mode': 'trang-backup_5bd75152.png',
    'bg_frame_horizontal': 'trang-camera-chup-2_96ecb3f6.png',
    'bg_frame_vertical': 'trang-camera-chup_945e6b98.png',
    'bg_preview_horizontal': 'trang-chon-hinh-frame-2_122eca11.png',
    'bg_preview_vertical': 'trang-chon-hinh-frame-2_93bd44b9.png',
    'bg_print': 'trang-in-2_808bc154.png',
    'bg_popup': 'trang-backup_d0b945f8.png',
    'bg_ads': '2_c6afb231.png',
    'bg_payment_notice': 'thanh-toan-2_0d64b99f.png',
    'content_payment_notice': 'contentpaymentnotice_32414f2e.png',
    'bg_frame': 'trang-chon-hinh-frame-2_923ed507.png',
    'bg_quantity': 'chon-so-luong-2_dffd4dd7.png',
    'bg_frame_square': 'trang-camera-chup-3_fc4b6da0.png',
    'btn_prev': 'thiet-ke-chua-co-ten-1_5655a52d.png',
    'btn_next': 'icon-arrow-left-da-sua_beac7db1.png',
    'btn_back': 'photo-app-5-da-sua-da-sua_7a8f73e9.png',
    'icon_arrow_left': 'icon-arrow-left-da-sua_6540982b.png',
    'icon_auto_capture': 'iconautocapture-da-sua_d0116d97.png',
}
BUTTON_TEXT_COLOR = '#101010'


def font(size):
    # Shipped with the module, so every server draws the same Vietnamese text
    return ImageFont.truetype(file_path('isd_photobooth/static/src/fonts/TTNorms.ttf'), size)


def png(image):
    out = io.BytesIO()
    image.save(out, 'PNG')
    return base64.b64encode(out.getvalue())


def frame_type_of(layout_type):
    slot = layout_type.layout_system_ids.filtered(lambda s: not s.is_qr)[:1]
    ratio = slot.width / slot.height
    if abs(ratio - 1) < 0.05:
        return '1_1'
    return '3_2' if ratio > 1 else '2_3'


def draw_frame(layout_type, theme, filled=False):
    """The print of layout_type: theme colours, holes where the photos go."""
    name, color, light = theme
    width = round(layout_type.viewbox_width * SCALE)
    height = round(layout_type.viewbox_height * SCALE)
    image = Image.new('RGBA', (width, height), color + (255,))
    draw = ImageDraw.Draw(image)
    # Opaque: the frame is drawn over the photos, only the holes may show them
    stripe = tuple(round(c * 0.65 + l * 0.35) for c, l in zip(color, light))
    # Stripes, to see that the frame is drawn over the photos
    for x in range(-height, width, 60):
        draw.line([(x, 0), (x + height, height)], fill=stripe + (255,), width=14)
    text_color = (255, 255, 255, 255) if sum(color) < 300 else (60, 60, 70, 255)
    for system in layout_type.layout_system_ids:
        box = [round(system.x * SCALE), round(system.y * SCALE),
               round((system.x + system.width) * SCALE),
               round((system.y + system.height) * SCALE)]
        if system.is_qr:
            draw.rectangle(box, fill=(255, 255, 255, 255))
        elif filled:
            draw.rectangle(box, fill=(200, 200, 205, 255), outline=light + (255,), width=6)
            size = min(box[2] - box[0], box[3] - box[1]) // 3
            draw.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), str(system.sequence),
                      font=font(size), fill=(120, 120, 130, 255), anchor='mm')
        else:
            draw.rectangle(box, fill=(0, 0, 0, 0))
    label = 'ISD TEST · %s · %s' % (layout_type.name, name)
    draw.text((width / 2, height - 6 * SCALE), label, font=font(5 * SCALE),
              fill=text_color, anchor='ms')
    return image


def draw_theme_tile(theme):
    name, color, light = theme
    image = Image.new('RGBA', (600, 400), light + (255,))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([30, 30, 570, 370], 40, fill=color + (255,))
    text_color = (255, 255, 255, 255) if sum(color) < 300 else (60, 60, 70, 255)
    draw.text((300, 200), name, font=font(56), fill=text_color, anchor='mm')
    return image


def delete_test_data(env):
    booths = env['isd.photobooth'].with_context(active_test=False).search(
        ['|', ('code', '=', TEST_CODE), ('name', '=like', PREFIX + '%')])
    env['isd.photobooth.transaction'].search([('photo_app_id', 'in', booths.ids)]).unlink()
    booths.unlink()
    for model in ('isd.photobooth.layout', 'isd.photobooth.theme',
                  'isd.photobooth.group', 'isd.photobooth.promotion'):
        env[model].with_context(active_test=False).search(
            [('name', '=like', PREFIX + '%')]).unlink()
    env['isd.photobooth.background'].with_context(active_test=False).search(
        [('image_filename', '=like', 'isdtest_%')]).unlink()
    env['isd.photobooth.promo.code'].with_context(active_test=False).search(
        [('code', 'in', PROMO_CODES)]).unlink()


def create_test_data(env):
    """Delete the test data, create it anew and return the booth."""
    delete_test_data(env)
    templates = env['isd.photobooth.layout.system.type']._ensure_templates()
    group = env['isd.photobooth.group'].create({'name': PREFIX + 'Chi nhánh test'})
    themes = env['isd.photobooth.theme'].create([{
        'name': PREFIX + theme[0],
        'background': png(draw_theme_tile(theme)),
        'background_filename': 'isdtest_theme_%d.png' % index,
    } for index, theme in enumerate(THEMES)])

    layouts = env['isd.photobooth.layout']
    for layout_type in templates.sorted('id'):
        if not layout_type.layout_system_ids.filtered(lambda s: not s.is_qr):
            continue
        frame_type = frame_type_of(layout_type)
        theme_lines = []
        for theme, theme_record in zip(THEMES, themes):
            background = env['isd.photobooth.background'].create({
                'frame_type': frame_type,
                'image': png(draw_frame(layout_type, theme)),
                'image_filename': 'isdtest_%s_%s.png' % (layout_type.name, theme_record.id),
            })
            theme_lines.append((0, 0, {
                'theme_id': theme_record.id, 'bg_layout_ids': [(6, 0, background.ids)]}))
        layouts |= layouts.create({
            'name': PREFIX + layout_type.name,
            'description': 'Layout test %s' % layout_type.name,
            'frame_type': frame_type,
            'layout_type': layout_type.name,
            'price': PRICE,
            'paper_size': '6x4' if layout_type.is_landscape else '4x6',
            'bg_color': ['#FFFFFF'],
            'image': png(draw_frame(layout_type, THEMES[0], filled=True)),
            'image_filename': 'isdtest_layout_%s.png' % layout_type.name,
            'layout_theme_ids': theme_lines,
        })

    booth = env['isd.photobooth'].create({
        'name': PREFIX + 'Máy test',
        'code': TEST_CODE,
        'group_id': group.id,
        'pm_cash': True,
        'dl_image': True,
        'cfg_color_button': BUTTON_TEXT_COLOR,
        'cfg_image_urls': {key: SCREEN_BASE_URL + name for key, name in SCREENS.items()},
        'layout_line_ids': [(0, 0, {'layout_id': layout.id, 'sequence': index})
                            for index, layout in enumerate(layouts, 1)],
        'theme_line_ids': [(0, 0, {'theme_id': theme.id, 'sequence': index})
                           for index, theme in enumerate(themes, 1)],
    })
    promotion = env['isd.photobooth.promotion'].create({
        'name': PREFIX + 'Miễn phí 100%',
        'type': 'coupon',
        'percent_off': 100,
        'amount_off': 0,
        'start_date': date.today() - timedelta(days=1),
        'end_date': date.today() + timedelta(days=365),
        'group_ids': [(6, 0, group.ids)],
    })
    env['isd.photobooth.promo.code'].create([
        {'code': code, 'promotion_id': promotion.id} for code in PROMO_CODES])
    return booth
