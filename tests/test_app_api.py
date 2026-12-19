# -*- coding: utf-8 -*-
import base64
import json
from unittest.mock import patch

from odoo import fields
from odoo.tests import HttpCase, tagged

PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
NUMBER = (int, float)


@tagged('post_install', '-at_install', 'isd_photobooth')
class TestAppApi(HttpCase):
    """Replays what the WPF app sends, and reads the answers as strictly."""

    def setUp(self):
        super().setUp()
        env = self.env
        self.group = env['isd.photobooth.group'].create({'name': 'Huế'})
        self.method = env['isd_payment.method'].create({
            'name': 'SePay', 'payment_provider': 'sepay', 'prefix': 'KCLICK',
            'provider_account_id': '0123', 'provider_secret': 'x', 'provider_host': 'https://example.com',
        })
        Background = env['isd.photobooth.background']
        self.bg = Background.create({'frame_type': '2_3', 'image_url': 'https://s3/bg1.png'})
        self.bg2 = Background.create({'frame_type': '2_3', 'image': base64.b64encode(PNG)})
        self.theme = env['isd.photobooth.theme'].create(
            {'name': 'Noel', 'background_url': 'https://s3/noel.png'})
        self.theme2 = env['isd.photobooth.theme'].create({'name': 'Anime'})
        self.hidden_theme = env['isd.photobooth.theme'].create({'name': 'Not on this booth'})
        self.layout = env['isd.photobooth.layout'].create({
            'name': 'Z dọc', 'frame_type': '2_3', 'layout_type': '2x2v', 'price': 70000,
            'paper_size': '4x6', 'bg_color': ['#FFFFFF'], 'image_url': 'https://s3/z.png',
            'layout_theme_ids': [
                (0, 0, {'theme_id': self.theme.id, 'bg_layout_ids': [(6, 0, (self.bg2 | self.bg).ids)]}),
                (0, 0, {'theme_id': self.theme2.id}),
                (0, 0, {'theme_id': self.hidden_theme.id}),
            ],
        })
        self.layout2 = env['isd.photobooth.layout'].create({
            'name': 'A ngang', 'frame_type': '3_2', 'layout_type': '1x4h', 'price': 50000,
            'frame_ratio': '4:3'})
        self.booth = env['isd.photobooth'].create({
            'name': 'Máy 1', 'group_id': self.group.id, 'pm_transfer': True, 'dl_video': True,
            'max_prints': 400, 'cfg_payment_method_id': self.method.id, 'cfg_branch': 'Huế - Máy 1',
            'cfg_bg_main': base64.b64encode(PNG),
            'layout_line_ids': [
                (0, 0, {'layout_id': self.layout.id, 'sequence': 1}),
                (0, 0, {'layout_id': self.layout2.id, 'sequence': 2})],
            'theme_line_ids': [
                (0, 0, {'theme_id': self.theme2.id, 'sequence': 1}),
                (0, 0, {'theme_id': self.theme.id, 'sequence': 2})],
        })
        self.token = None

    # -- the app ---------------------------------------------------------
    def call(self, path, data=None, status=200, files=None, token=None):
        headers = {'Authorization': token or self.token or ''}
        body = None
        if data is not None:
            headers['Content-Type'] = 'application/json; charset=utf-8'
            body = json.dumps(data)
        response = self.url_open(path, data=body, files=files, headers=headers)
        self.assertEqual(response.status_code, status, response.text)
        self.env.invalidate_all()
        return response.json()

    def install(self):
        result = self.call('/api/v1/apps/setup_photoapp', {'code': self.booth.code})
        self.token = result['access_token']
        return result

    def app(self, path, *args, **kwargs):
        return self.call(f'/api/v1/apps/{self.booth.id}/{path}', *args, **kwargs)

    def pay(self, quantity=2, **data):
        return self.env['isd.photobooth.transaction'].browse(self.app('payments/create', {
            'layout_id': self.layout.id, 'quantity': quantity, 'payment_provider': 'cash',
            'payment_id': 0, 'real_price': 0, 'promo_code': None, **data})['payment_id'])

    def confirm(self, transaction, provider, amount):
        return self.app('payments/confirm', {
            'layout_id': 0, 'quantity': 0, 'payment_provider': provider,
            'payment_id': transaction.id, 'real_price': amount, 'promo_code': None})

    # -- installation ----------------------------------------------------
    def test_install(self):
        error = self.call('/api/v1/apps/setup_photoapp', {'code': 'NOPE'}, status=400)
        self.assertEqual(error, {
            'message': 'Photo app not found', 'error_code': 'base_api_exception',
            'detail': 'Photo app not found'})
        result = self.install()
        self.assertEqual(result['id'], self.booth.id)
        # .NET refuses an Authorization scheme with other characters
        self.assertRegex(self.token, r'^[A-Za-z0-9_-]+$')
        self.assertEqual(self.booth.status, 'installed')
        # The home page of the app looks for this very message
        error = self.call('/api/v1/apps/setup_photoapp', {'code': self.booth.code}, status=400)
        self.assertEqual(error['message'], 'Photo app is already installed')

    def test_reinstall(self):
        self.install()
        old_token = self.token
        self.booth.action_reset_installation()
        # The machine in use goes on until the code is typed on another one
        self.app('info')
        self.install()
        self.assertNotEqual(self.token, old_token)
        self.app('info')
        self.app('info', status=403, token=old_token)

    def test_token(self):
        self.app('info', status=403)
        self.app('info', status=403, token='wrong')
        self.app('info', status=403, token=self.booth.code)
        self.install()
        other = self.env['isd.photobooth'].create({'name': 'Máy 2'})
        self.call(f'/api/v1/apps/{other.id}/info', status=403)
        self.booth.active = False
        self.app('info', status=403)

    # -- configuration ---------------------------------------------------
    def test_info(self):
        info = self.install()
        info.pop('access_token')
        self.assertEqual(self.app('info'), info)
        self.assertEqual(info['payment_method'], ['cash', 'transfer'])
        self.assertEqual(info['download_media_type'], ['image', 'video'])
        self.assertEqual(info['max_prints'], 400)
        # The database of the app has no place for an empty color
        self.assertEqual(info['font_color'], '#5a93cf')
        self.assertIsInstance(info['last_meta_updated_at'], str)
        config = info['config_photo_app']
        for key, value in config.items():
            self.assertIsInstance(value, str, key)
            self.assertTrue(value, key)
        self.assertEqual(config['is_hide_label_theme'], 'false')
        self.assertEqual(config['branch_category'], 'Huế - Máy 1')
        self.assertEqual(config['payment_gateway'], 'sepay')
        base = f'/api/payment/{self.method.id}'
        self.assertTrue(config['api_create_qrcode'].endswith(f'{base}/create'))
        self.assertTrue(config['api_check_transaction'].endswith(f'{base}/confirm'))
        self.assertNotIn('bg_print', config)
        self.booth.cfg_api_create_qrcode = 'https://other/create'
        self.assertEqual(
            self.app('info')['config_photo_app']['api_create_qrcode'], 'https://other/create')

    def test_pictures_without_s3(self):
        url = self.install()['config_photo_app']['bg_main']
        path = url[url.index('/api/'):]
        response = self.url_open(path)
        self.assertEqual((response.status_code, response.content), (200, PNG))
        signature = path.split('/')[6]
        self.assertEqual(
            self.url_open(path.replace(signature, '0' * 32)).status_code, 404)
        # Any other attachment stays private
        secret = self.env['ir.attachment'].create({'name': 'secret', 'raw': b'secret'})
        self.assertEqual(self.url_open(
            f'/api/v1/apps/image/{secret.id}/{signature}/x.png').status_code, 404)

    def test_layouts(self):
        self.install()
        layouts = self.app('layouts')
        # The order of the booth, not of the names
        self.assertEqual([layout['name'] for layout in layouts], ['Z dọc', 'A ngang'])
        layout = layouts[0]
        self.assertEqual(
            {key: layout[key] for key in layout if key not in ('themes', 'id')}, {
                'name': 'Z dọc', 'image_url': 'https://s3/z.png', 'frame_type': 'vertical',
                'layout_type': '2x2v', 'price': 70000.0, 'bg_color': ['#FFFFFF'],
                'bg_layouts': [], 'paper_size': '4x6', 'frame_ratio': '2:3', 'description': None})
        self.assertEqual(
            [theme['theme_type']['name'] for theme in layout['themes']], ['Anime', 'Noel'])
        backgrounds = layout['themes'][1]['bg_layouts']
        self.assertEqual([b['id'] for b in backgrounds], [self.bg.id, self.bg2.id])
        self.assertEqual(backgrounds[0], {
            'id': self.bg.id, 'frame_type': 'vertical', 'image_url': 'https://s3/bg1.png'})
        self.assertIn('/api/v1/apps/image/', backgrounds[1]['image_url'])
        self.assertEqual((layouts[1]['frame_type'], layouts[1]['frame_ratio']), ('horizontal', '4:3'))
        self.assertEqual((layouts[1]['themes'], layouts[1]['bg_color']), ([], []))
        self.layout2.active = False
        self.assertEqual(len(self.app('layouts')), 1)

    def test_layouts_system(self):
        self.install()
        own = self.env['isd.photobooth'].create({'name': 'Máy 2'})
        own.action_initialize_default_layouts()
        types = self.call('/api/v1/apps/layouts_system')
        self.assertEqual({t['photo_app_id'] for t in types}, {None})
        layout_type = next(t for t in types if t['name'] == self.layout.layout_type)
        # No null where the app has a number: it would not read the list at all
        for key, value in layout_type.items():
            if key in ('isCutted', 'isLandscape'):
                self.assertIsInstance(value, bool, key)
            elif key not in ('name', 'photo_app_id', 'layout_systems'):
                self.assertIsInstance(value, NUMBER, key)
        self.assertEqual((layout_type['viewBoxWidth'], layout_type['viewBoxHeight']), (289.13, 430.87))
        frame = layout_type['layout_systems'][0]
        self.assertEqual({key: frame[key] for key in frame if key not in ('id', 'layout_system_type_id')}, {
            'no': 1, 'name': 'image', 'X': 17.5, 'Y': 8.25, 'width': 125.0, 'height': 187.5, 'isQr': False})
        self.assertEqual([f['isQr'] for f in layout_type['layout_systems']], [False] * 4 + [True])
        self.booth.action_initialize_default_layouts()
        types = self.call('/api/v1/apps/layouts_system')
        self.assertEqual({t['photo_app_id'] for t in types}, {None, self.booth.id})

    def test_check_version(self):
        Version = self.env['isd.photobooth.app.version']
        Version.search([]).status = 'disabled'
        nothing = {'action': None, 'package_url': None, 'version': None, 'message': 'No update available'}
        url = '/api/v1/apps/check_version?version='
        self.assertEqual(self.call(url + '1.4.27'), nothing)
        Version.create({'version': '1.4.30', 'package_url': 'https://s3/30.zip'})
        Version.create({'version': '1.4.9', 'package_url': 'https://s3/9.zip'})
        self.assertEqual(self.call(url + '1.4.27'), {
            'action': 'update', 'package_url': 'https://s3/30.zip', 'version': '1.4.30',
            'message': 'Update available'})
        self.assertEqual(self.call(url + '1.4.30'), nothing)
        self.assertEqual(self.call(url + '1.10.0'), nothing)

    # -- hardware --------------------------------------------------------
    def test_ping(self):
        self.install()
        meta = self.booth.last_meta_updated_at
        self.assertEqual(self.app('ping', {
            'connection': True, 'camera': True, 'bill_acceptor': False, 'printer': True,
            'printer_paper_count': 0}), {'message': 'pong'})
        # After a print: what was just printed, and not a word on connection
        for count in (2, 4):
            self.app('ping', {
                'printer_paper_count': count, 'printer': True, 'camera': True, 'bill_acceptor': True})
        self.assertEqual(self.booth.printer_paper_count, 6)
        self.assertTrue(self.booth.hardware_health_data['connection'])
        self.assertTrue(self.booth.hw_bill_acceptor)
        # The app would download all its pictures again
        self.assertEqual(self.booth.last_meta_updated_at, meta)
        self.app('ping', {'printer_paper_count': 'two'}, status=422)
        url = f'/api/v1/apps_status/{self.booth.id}/reset_printer/'
        self.assertEqual(self.call(url, {}), {'message': 'Printer reset successfully.'})
        self.assertEqual(self.booth.printer_paper_count, 0)

    # -- payments --------------------------------------------------------
    def test_pay_with_bills(self):
        self.install()
        transaction = self.pay(quantity=4)
        self.assertEqual((transaction.price, transaction.status), (140000, 'draft'))
        self.assertEqual(self.confirm(transaction, 'cash', 100000), {'status': 'active'})
        self.assertEqual(self.confirm(transaction, 'cash', 50000), {'status': 'active'})
        # Going on to the camera
        self.assertEqual(self.confirm(transaction, 'cash', 0), {'status': 'active'})
        self.assertEqual(transaction.real_price, 150000)
        self.confirm(transaction, 'fix', -10000)
        self.assertEqual((transaction.real_price, transaction.payment_provider), (140000, 'fix'))

    def test_other_ways_to_pay(self):
        self.install()
        transaction = self.pay()
        self.assertEqual(self.confirm(transaction, 'cash', 0), {'status': 'draft'})
        self.assertEqual(self.confirm(transaction, 'topup', 0), {'status': 'active'})
        self.assertEqual(transaction.price, 70000)
        self.layout.price = 0
        self.assertEqual(self.confirm(self.pay(), 'cash', 0), {'status': 'active'})

    def test_payment_errors(self):
        self.install()
        self.app('payments/create', {'layout_id': 0, 'quantity': 2}, status=400)
        self.app('payments/create', {'layout_id': self.layout.id, 'quantity': 0}, status=422)
        self.app('payments/create', {'quantity': 2}, status=422)
        other = self.env['isd.photobooth.transaction'].create({
            'photo_app_id': self.env['isd.photobooth'].create({'name': 'Máy 2'}).id, 'price': 1})
        error = self.app('payments/confirm', {
            'payment_id': other.id, 'payment_provider': 'cash', 'real_price': 1}, status=400)
        self.assertEqual(error['message'], 'Transaction not found.')
        self.app('payments/confirm', {
            'payment_id': other.id, 'payment_provider': 'gold', 'real_price': 1}, status=400)

    def promo(self, code, **vals):
        today = fields.Date.today()
        return self.env['isd.photobooth.promo.code'].create({
            'code': code,
            'promotion_id': self.env['isd.photobooth.promotion'].create({
                'name': code, 'type': 'voucher', 'amount_off': 20000,
                'start_date': fields.Date.subtract(today, days=2),
                'end_date': fields.Date.add(today, days=2),
                'group_ids': [(6, 0, self.group.ids)], **vals}).id,
        })

    def test_promo_code(self):
        self.install()
        promo = self.promo('GIAM20')
        self.assertEqual(self.app('check_promo_code?code=GIAM20'), {
            'type': 'voucher', 'amount_off': 20000.0, 'percent_off': 0.0})
        transaction = self.pay()
        data = {'payment_id': transaction.id, 'promo_code': 'GIAM20'}
        self.assertEqual(self.app('payments/pre_confirm', data), {'status': 'success'})
        self.assertEqual((transaction.price, promo.status), (50000, 'unused'))
        error = self.app('payments/pre_confirm', data, status=400)
        self.assertEqual(error['message'], 'Transaction already has a promo code.')
        self.assertEqual(transaction.price, 50000)
        self.confirm(transaction, 'cash', 50000)
        self.confirm(transaction, 'cash', 0)
        self.assertEqual((promo.status, promo.promotion_id.used_count), ('used', 1))
        error = self.app('check_promo_code?code=GIAM20', status=400)
        self.assertEqual(error['message'], 'Promo code already used')

    def test_promo_code_refused(self):
        self.install()
        self.promo('HET', end_date=fields.Date.subtract(fields.Date.today(), days=2))
        self.promo('KHAC', group_ids=[(6, 0, self.group.create({'name': 'Vinh'}).ids)])
        self.promo('TATCA', type='coupon', percent_off=200, group_ids=False)
        for code, message in (
                ('KHONG', 'Promo code not found'),
                ('HET', 'Promo code not valid for this promotion'),
                ('KHAC', 'Promo code not valid for this group')):
            error = self.app(f'check_promo_code?code={code}', status=400)
            self.assertEqual(error['message'], message)
        count = self.env['isd.photobooth.transaction'].search_count([])
        data = {'layout_id': self.layout.id, 'quantity': 2, 'promo_code': 'KHAC'}
        self.app('payments/create', data, status=400)
        self.assertEqual(self.env['isd.photobooth.transaction'].search_count([]), count)
        self.assertEqual(self.pay(promo_code='TATCA').price, 0)
        self.assertEqual(self.app('payments/calc', {**data, 'promo_code': None}), {'cost': 70000.0})

    # -- photos ----------------------------------------------------------
    def test_media_upload(self):
        self.install()
        transaction = self.pay()
        uploaded = []

        def uploader(service, expires_in=None):
            def upload(data, name, mime_type):
                uploaded.append((name, mime_type, len(data), expires_in))
                return f'https://s3/{name}'
            return upload

        service = 'odoo.addons.isd_photobooth.services.s3_service.PhotoboothS3Service'
        files = [
            ('images', ('image.png', PNG, 'image/png')),
            ('images', ('IMG_1.JPG', b'jpg', 'image/jpeg')),
            ('video', ('v.mp4', b'mp4!', 'video/mp4')),
        ]
        path = f'payments/{transaction.id}/media_upload'
        with patch(f'{service}.is_configured', return_value=True), \
                patch(f'{service}._uploader', uploader):
            # Twice: the app sends everything again when it got no answer
            for _attempt in range(2):
                result = self.app(path, files=files)
        self.assertEqual(sorted(uploaded)[-2:], [('v.mp4', 'video/mp4', 4, 259200)] * 2)
        self.assertEqual(
            transaction.medias, ['https://s3/image.png', 'https://s3/IMG_1.JPG', 'https://s3/v.mp4'])
        self.assertEqual(list(result), ['web_medias_url'])
        url = result['web_medias_url']
        page = self.url_open(url[url.index('/photo-download/'):])
        for name in ('image.png', 'IMG_1.JPG', 'v.mp4'):
            self.assertIn(f'https://s3/{name}', page.text)
        model = 'odoo.addons.isd_photobooth.models.isd_photobooth_transaction.IsdPhotoboothTransaction'
        with patch(f'{service}.is_configured', return_value=False), \
                patch(f'{model}._media_local_storage', return_value=None):
            error = self.app(path, files=files, status=500)
        self.assertEqual(error['error_code'], 'STORAGE_NOT_CONFIGURED')

    def test_media_upload_without_s3(self):
        """No S3 anywhere: the files go to the local storage of ISD Media."""
        self.install()
        transaction = self.pay()
        stored = {}

        class LocalStorage:
            def upload(self, data, name, mime_type):
                stored[f'media/{name}'] = data
                return f'media/{name}'

            def get_url(self, key):
                return f'/isd_media/file/{key}'

        service = 'odoo.addons.isd_photobooth.services.s3_service.PhotoboothS3Service'
        model = 'odoo.addons.isd_photobooth.models.isd_photobooth_transaction.IsdPhotoboothTransaction'
        files = [
            ('images', ('image.png', PNG, 'image/png')),
            ('video', ('v.mp4', b'mp4!', 'video/mp4')),
        ]
        with patch(f'{service}.is_configured', return_value=False), \
                patch(f'{model}._media_local_storage', return_value=LocalStorage()):
            result = self.app(f'payments/{transaction.id}/media_upload', files=files)
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url').rstrip('/')
        self.assertEqual(stored, {'media/image.png': PNG, 'media/v.mp4': b'mp4!'})
        self.assertEqual(transaction.medias, [
            f'{base_url}/isd_media/file/media/image.png', f'{base_url}/isd_media/file/media/v.mp4'])
        url = result['web_medias_url']
        page = self.url_open(url[url.index('/photo-download/'):])
        self.assertIn('/isd_media/file/media/image.png', page.text)
