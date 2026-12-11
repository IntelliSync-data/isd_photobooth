# -*- coding: utf-8 -*-
import base64
import json
from unittest.mock import patch

from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, TransactionCase, tagged

from ..tools.layout_file import LayoutFileError, read_layout_file
from .test_app_api import PNG

S3 = 'odoo.addons.isd_photobooth.services.s3_service.PhotoboothS3Service'


@tagged('post_install', '-at_install', 'isd_photobooth')
class TestPhotobooth(TransactionCase):

    def setUp(self):
        super().setUp()
        self.Type = self.env['isd.photobooth.layout.system.type']
        self.layouts = self.env['isd.photobooth.layout'].create([
            {'name': name, 'frame_type': '3_2'} for name in 'ABC'])
        self.booth = self.env['isd.photobooth'].create({'name': 'Máy 1'})

    def _age(self):
        self.booth.last_meta_updated_at = '2020-01-01 00:00:00'

    def test_layout_order(self):
        a, b, c = self.layouts
        self.booth.layout_ids = c | a
        self.assertEqual(self.booth.layout_line_ids.layout_id, self.booth.layout_ids)
        self.booth.layout_line_ids.filtered(lambda line: line.layout_id == c).sequence = 1
        self.booth.layout_line_ids.filtered(lambda line: line.layout_id == a).sequence = 2
        self.booth.invalidate_recordset()
        self.assertEqual(self.booth.layout_ids.ids, [c.id, a.id])
        self.booth.layout_ids |= b
        self.booth.invalidate_recordset()
        self.assertEqual(self.booth.layout_ids.ids, [c.id, a.id, b.id])
        self.assertIn(self.booth, self.env['isd.photobooth'].search([('layout_ids', 'in', b.ids)]))
        self.booth.layout_ids = b
        self.assertEqual(self.booth.layout_line_ids.layout_id, b)

    def test_changes_reach_the_app(self):
        theme = self.env['isd.photobooth.theme'].create({'name': 'T'})
        background = self.env['isd.photobooth.background'].create({'frame_type': '3_2'})
        layout = self.layouts[0]
        layout.layout_theme_ids = [
            (0, 0, {'theme_id': theme.id, 'bg_layout_ids': [(6, 0, background.ids)]})]
        self.booth.write({'layout_ids': layout, 'theme_ids': theme})
        for change in (
                lambda: self.booth.write({'cfg_color_button': '#FFFFFF'}),
                lambda: layout.write({'price': 1}),
                lambda: theme.write({'name': 'T2'}),
                lambda: background.write({'image_url': 'https://s3/x.png'}),
                lambda: layout.layout_theme_ids.unlink()):
            self._age()
            change()
            self.assertGreater(self.booth.last_meta_updated_at.year, 2020)
        self._age()
        self.layouts[1].price = 1
        self.booth.action_reset_printer()
        self.assertEqual(self.booth.last_meta_updated_at.year, 2020)

    def test_config_pictures_on_s3(self):
        with patch(f'{S3}.is_configured', return_value=True), \
                patch(f'{S3}.upload_asset', lambda service, data, name, mime: f'https://s3/{name}'):
            self.booth.cfg_bg_main = base64.b64encode(PNG)
            self.booth.cfg_bg_popup = base64.b64encode(PNG)
            config = self.booth.config_photo_app
            self.assertEqual(
                (config['bg_main'], config['bg_popup']), ('https://s3/bg_main.png', 'https://s3/bg_popup.png'))
            self.booth.cfg_bg_main = False
        self.assertNotIn('bg_main', self.booth.config_photo_app)
        self.assertEqual(self.booth.config_photo_app['bg_popup'], 'https://s3/bg_popup.png')

    def test_print_configs(self):
        templates = self.Type.search([('photobooth_id', '=', False)])
        self.assertGreaterEqual(len(templates), 10)
        self.booth.action_initialize_default_layouts()
        own = self.booth.layout_system_type_ids
        self.assertEqual(set(own.mapped('name')), set(templates.mapped('name')))
        own[0].print_top = 99
        own[1].unlink()
        self.booth.action_initialize_default_layouts()
        self.assertEqual(len(self.booth.layout_system_type_ids), len(templates))
        self.assertEqual(own[0].print_top, 99)
        with self.assertRaises(ValidationError):
            own[0].copy()
        clone = self.env['isd.photobooth'].browse(self.booth.action_clone()['res_id'])
        self.assertEqual(clone.layout_system_type_ids.mapped('photo_count'),
                         self.booth.layout_system_type_ids.mapped('photo_count'))
        self.assertEqual(clone.status, 'not_yet')

    def test_layout_follows_template(self):
        form = Form(self.env['isd.photobooth.layout'])
        form.name = 'Sọc'
        form.layout_type = '1x3square'
        layout = form.save()
        self.assertEqual(
            (layout.frame_type, layout.frame_ratio, layout.paper_size), ('1_1', '1:1', '2x6'))
        layout.bg_color_text = '#fff; #F7C6D9'
        self.assertEqual(layout.bg_color, ['#fff', '#F7C6D9'])
        with self.assertRaises(ValidationError):
            layout.bg_color_text = 'pink'
        with self.assertRaises(ValidationError):
            layout.frame_ratio = 'wide'

    def test_export_then_import(self):
        template = self.Type.search([('photobooth_id', '=', False), ('name', '=', '2x2v')])
        values = template._to_values()
        data = template._export_dicts()
        data[0]['name'] = 'moi'
        data[0]['systems'][0]['x'] = 1
        attachment = self.env['ir.attachment'].create({
            'name': 'x.json', 'raw': json.dumps({'success': True, 'data': data}).encode()})
        wizard = self.env['isd.photobooth.layout.import'].create(
            {'attachment_ids': [(6, 0, attachment.ids)]})
        for _attempt in range(2):
            wizard.action_import()
        new = self.Type.search([('photobooth_id', '=', False), ('name', '=', 'moi')])
        self.assertEqual(len(new), 1)
        values['name'] = 'moi'
        values['systems'][0]['x'] = 1
        self.assertEqual(new._to_values(), values)
        # A new layout type can be chosen on the layouts at once
        self.layouts[0].layout_type = 'moi'

    def test_bad_files(self):
        frame = {'no': 1, 'x': 0, 'y': 0, 'width': 3, 'height': 2}
        qr = {'no': 2, 'x': 0, 'y': 0, 'width': 1, 'height': 1, 'is_qr': True}
        layout = {'name': 'x', 'view_box_width': '289.13', 'view_box_height': '430.87'}
        good = {**layout, 'systems': [frame, qr]}
        self.assertEqual(read_layout_file('x', json.dumps(good).encode())[0]['actual_width'], 440)
        svg = '<svg><metadata id="isd-layout">%s</metadata></svg>' % json.dumps(
            {**layout, 'frames': [frame, {**qr, 'is_qr': None, 'type': 'qr'}]}).replace('"', '&quot;')
        self.assertEqual(len(read_layout_file('x.svg', svg.encode())[0]['systems']), 2)
        for content in (
                b'', b'[]', b'\xff\xfe', b'<svg/>', b'{"data": [1]}',
                json.dumps({**layout, 'systems': [frame]}).encode(),
                json.dumps({**layout, 'systems': [frame, {**frame, 'height': 3}, qr]}).encode(),
                json.dumps({**good, 'view_box_width': 'wide'}).encode(),
                json.dumps({**good, 'systems': [{'no': 1}]}).encode()):
            with self.assertRaises(LayoutFileError, msg=content):
                read_layout_file('x', content)
        with self.assertRaises(UserError):
            self.Type._save_templates(read_layout_file('x', json.dumps([good, good]).encode()))

    def test_audit_log(self):
        Log = self.env['isd.photobooth.audit.log']
        self.booth.name = 'Máy 2'
        domain = [('model_name', '=', 'isd.photobooth'), ('model_id', '=', self.booth.id)]
        log = Log.search(domain + [('action', '=', 'update')])
        self.assertEqual(log.data['changes'], {'name': {'old': 'Máy 1', 'new': 'Máy 2'}})
        self.booth._app_ping({'printer': True})
        self.assertEqual(Log.search_count(domain), 2)
