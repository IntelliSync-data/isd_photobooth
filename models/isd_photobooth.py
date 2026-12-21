# -*- coding: utf-8 -*-

import base64
import hashlib
import logging
import re
import secrets
import uuid

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

from ..tools.app_error import AppError
from .isd_photobooth_app_mixin import app_image_url

_logger = logging.getLogger(__name__)

# Text color of the photo app when the booth has none; its database needs one
DEFAULT_FONT_COLOR = '#5a93cf'

# Written while the booth runs. Anything else is configuration, and the photo
# app downloads its pictures again when the configuration changes.
_RUNTIME_FIELDS = {
    'hardware_health_data', 'printer_paper_count', 'last_meta_updated_at',
    'last_ping_at', 'status', 'app_token_hash', 'active', 'deleted_at',
}


class IsdPhotobooth(models.Model):
    _name = 'isd.photobooth'
    _inherit = 'isd.photobooth.audit.mixin'
    _description = 'Photo Booth'
    _order = 'name'
    _rec_name = 'name'
    _audit_fields = (
        'name', 'code', 'status', 'group_id', 'config_photo_app',
        'payment_method', 'download_media_type', 'max_prints', 'deleted_at',
    )

    name = fields.Char('Name', required=True)
    code = fields.Char('Code', readonly=True, copy=False, index=True)
    status = fields.Selection([
        ('not_yet', 'Not Yet'),
        ('installed', 'Installed'),
    ], string='Status', default='not_yet', required=True, copy=False,
        help='Installed: the code was typed on a machine. Set it back to Not Yet '
             'to type the code on another machine.')
    app_token_hash = fields.Char(copy=False, index=True, groups='base.group_system')

    # Payment & Download — checkboxes
    pm_cash = fields.Boolean('Cash', default=True)
    pm_free = fields.Boolean('Free')
    pm_transfer = fields.Boolean('Transfer')
    payment_method = fields.Json(
        'Payment Methods', compute='_compute_payment_method', store=True,
    )

    dl_image = fields.Boolean('Image', default=True)
    dl_original_images = fields.Boolean('Original Images')
    dl_video = fields.Boolean('Video')
    download_media_type = fields.Json(
        'Download Media Types', compute='_compute_download_media_type', store=True,
    )

    # Hardware
    max_prints = fields.Integer('Max Prints', default=0)
    printer_paper_count = fields.Integer(
        'Printer Paper Count', default=0, copy=False,
        help='Sheets printed since the last reset')
    hardware_health_data = fields.Json(
        'Hardware Health', readonly=True, copy=False,
        help='JSON: {printer: bool, camera: bool, bill_acceptor: bool}'
    )
    hw_printer = fields.Boolean('Printer', compute='_compute_hardware')
    hw_camera = fields.Boolean('Camera', compute='_compute_hardware')
    hw_bill_acceptor = fields.Boolean('Bill Acceptor', compute='_compute_hardware')
    last_ping_at = fields.Datetime('Last Contact', readonly=True, copy=False)
    last_meta_updated_at = fields.Datetime(
        'Last Meta Updated', readonly=True, copy=False,
        default=fields.Datetime.now,
        help='Last change of the configuration; the photo app downloads the '
             'pictures again when it moves')

    # ── App Config: Layout & Theme ──
    cfg_is_display_layout_description = fields.Boolean('Display Layout Description', default=False)

    # ── App Config: Bank Customization ──
    cfg_payment_method_id = fields.Many2one(
        'isd_payment.method', string='Payment Method',
        help='Link to payment method for bank info (name, account number, prefix)',
    )
    cfg_branch = fields.Char(
        'Branch',
        help='Branch/machine identifier sent to payment API (e.g. "Huế - Máy 1")',
    )
    cfg_api_create_qrcode = fields.Char(
        'QR Code API',
        help='Where the photo app creates the payment QR code. Leave empty to '
             'use the payment method above.')
    cfg_api_check_transaction = fields.Char(
        'Payment Check API',
        help='Where the photo app checks that the QR code was paid. Leave empty '
             'to use the payment method above.')
    cfg_waiting_payment = fields.Char(
        'Waiting Message', help='Shown under the QR code while waiting for the money')

    # ── App Config: UI Customization ──
    # Colors
    cfg_title_font_color = fields.Char('Title Font Color')
    cfg_color_button = fields.Char('Button Text Color')
    cfg_bg_button = fields.Char('Button Background Color')

    # Images (exact order from React source)
    cfg_btn_back = fields.Image('Back Button Icon', attachment=True)
    cfg_bg_main = fields.Image('Home Screen BG', attachment=True)
    cfg_bg_layout = fields.Image('Layout Screen BG', attachment=True)
    cfg_bg_theme = fields.Image('Theme Screen BG', attachment=True)
    cfg_is_hide_label_theme = fields.Boolean('Hide Theme Labels', default=False)
    cfg_cell_theme_font_color = fields.Char('Theme Cell Font Color', default='#FFFFFF')
    cfg_bg_frame = fields.Image('Frame Screen BG', attachment=True)
    cfg_btn_prev = fields.Image('Previous Button Icon', attachment=True)
    cfg_btn_next = fields.Image('Next Button Icon', attachment=True)
    cfg_bg_quantity = fields.Image('Quantity Screen BG', attachment=True)
    cfg_icon_arrow_left = fields.Image('Arrow Right Icon', attachment=True)
    cfg_bg_payment = fields.Image('Payment Screen BG', attachment=True)
    cfg_bg_payment_notice = fields.Image('Payment Notice Screen BG', attachment=True)
    cfg_content_payment_notice = fields.Image('Payment Notice Content', attachment=True)
    cfg_bg_camera_mode = fields.Image('Camera Mode Screen BG', attachment=True)
    cfg_icon_auto_capture = fields.Image('Auto Capture Icon', attachment=True)
    cfg_icon_remote_capture = fields.Image('Remote Capture Icon', attachment=True)
    cfg_bg_frame_horizontal = fields.Image('Horizontal Capture BG', attachment=True)
    cfg_bg_frame_vertical = fields.Image('Vertical Capture BG', attachment=True)
    cfg_bg_camera = fields.Image(
        'Camera Screen BG (one for all ratios)', attachment=True,
        help='Picture without a hole; the photo app cuts the hole to the ratio of '
             'the layout. Leave empty to use the three capture BGs.')
    cfg_camera_label_time = fields.Image('Camera Time Label', attachment=True)
    cfg_camera_label_quantity = fields.Image('Camera Quantity Label', attachment=True)
    cfg_bg_frame_square = fields.Image('Square Capture BG', attachment=True)
    cfg_bg_preview_horizontal = fields.Image('Horizontal Preview BG', attachment=True)
    cfg_bg_preview_vertical = fields.Image('Vertical Preview BG', attachment=True)
    cfg_bg_print = fields.Image('Print Screen BG', attachment=True)
    cfg_btn_home = fields.Image('Home Button Icon', attachment=True)
    cfg_bg_popup = fields.Image('Popup BG', attachment=True)
    cfg_bg_ads = fields.Image('Ads Screen BG', attachment=True)
    cfg_url_ads = fields.Char('Advertisement URL')
    cfg_image_urls = fields.Json('Config Image URLs', help='S3 URLs for cfg_* image fields')

    # Computed JSON for API
    config_photo_app = fields.Json(
        'App Configuration', compute='_compute_config_photo_app',
    )

    # Relations
    group_id = fields.Many2one(
        'isd.photobooth.group', string='Group / Location',
        ondelete='set null'
    )
    layout_line_ids = fields.One2many(
        'isd.photobooth.layout.line', 'photobooth_id', string='Layouts', copy=True)
    theme_line_ids = fields.One2many(
        'isd.photobooth.theme.line', 'photobooth_id', string='Themes', copy=True)
    layout_ids = fields.Many2many(
        'isd.photobooth.layout', string='All Layouts',
        compute='_compute_layout_ids', inverse='_inverse_layout_ids',
        search='_search_layout_ids')
    theme_ids = fields.Many2many(
        'isd.photobooth.theme', string='All Themes',
        compute='_compute_theme_ids', inverse='_inverse_theme_ids',
        search='_search_theme_ids')
    layout_system_type_ids = fields.One2many(
        'isd.photobooth.layout.system.type', 'photobooth_id',
        string='Layout System Types'
    )

    active = fields.Boolean('Active', default=True)
    deleted_at = fields.Datetime('Deleted At', readonly=True, copy=False)

    _unique_code = models.Constraint(
        'UNIQUE(code)',
        'Photo Booth code must be unique.',
    )

    # Mapping: config JSON key -> Odoo field name (text/bool fields only)
    _CONFIG_TEXT_MAP = {
        'is_display_layout_description': 'cfg_is_display_layout_description',
        'font_color': 'cfg_title_font_color',
        'color_button': 'cfg_color_button',
        'bg_button': 'cfg_bg_button',
        'cell_theme_font_color': 'cfg_cell_theme_font_color',
        'is_hide_label_theme': 'cfg_is_hide_label_theme',
        'url_ads': 'cfg_url_ads',
        'waiting_payment': 'cfg_waiting_payment',
    }

    # Mapping: config JSON key -> Odoo field name (image fields)
    _CONFIG_IMAGE_MAP = {
        'btn_back': 'cfg_btn_back',
        'bg_main': 'cfg_bg_main',
        'bg_layout': 'cfg_bg_layout',
        'bg_theme': 'cfg_bg_theme',
        'bg_frame': 'cfg_bg_frame',
        'btn_prev': 'cfg_btn_prev',
        'btn_next': 'cfg_btn_next',
        'bg_quantity': 'cfg_bg_quantity',
        'icon_arrow_left': 'cfg_icon_arrow_left',
        'bg_payment': 'cfg_bg_payment',
        'bg_payment_notice': 'cfg_bg_payment_notice',
        'content_payment_notice': 'cfg_content_payment_notice',
        'bg_camera_mode': 'cfg_bg_camera_mode',
        'icon_auto_capture': 'cfg_icon_auto_capture',
        'icon_remote_capture': 'cfg_icon_remote_capture',
        'bg_frame_horizontal': 'cfg_bg_frame_horizontal',
        'bg_frame_vertical': 'cfg_bg_frame_vertical',
        'bg_camera': 'cfg_bg_camera',
        'camera_label_time': 'cfg_camera_label_time',
        'camera_label_quantity': 'cfg_camera_label_quantity',
        'bg_frame_square': 'cfg_bg_frame_square',
        'bg_preview_horizontal': 'cfg_bg_preview_horizontal',
        'bg_preview_vertical': 'cfg_bg_preview_vertical',
        'bg_print': 'cfg_bg_print',
        'btn_home': 'cfg_btn_home',
        'bg_popup': 'cfg_bg_popup',
        'bg_ads': 'cfg_bg_ads',
    }

    _BOOL_CONFIG_KEYS = {'is_display_layout_description', 'is_hide_label_theme'}

    @api.depends('pm_cash', 'pm_free', 'pm_transfer')
    def _compute_payment_method(self):
        mapping = [('pm_cash', 'cash'), ('pm_free', 'free'), ('pm_transfer', 'transfer')]
        for record in self:
            record.payment_method = [v for f, v in mapping if record[f]]

    @api.depends('dl_image', 'dl_original_images', 'dl_video')
    def _compute_download_media_type(self):
        mapping = [('dl_image', 'image'), ('dl_original_images', 'original_images'), ('dl_video', 'video')]
        for record in self:
            record.download_media_type = [v for f, v in mapping if record[f]]

    @api.depends('hardware_health_data')
    def _compute_hardware(self):
        for record in self:
            health = record.hardware_health_data or {}
            record.hw_printer = bool(health.get('printer'))
            record.hw_camera = bool(health.get('camera'))
            record.hw_bill_acceptor = bool(health.get('bill_acceptor'))

    # ------------------------------------------------------------------
    # Layouts and themes, in the order of their lines
    # ------------------------------------------------------------------

    @api.depends('layout_line_ids.layout_id', 'layout_line_ids.sequence')
    def _compute_layout_ids(self):
        for record in self:
            record.layout_ids = record.layout_line_ids.layout_id

    @api.depends('theme_line_ids.theme_id', 'theme_line_ids.sequence')
    def _compute_theme_ids(self):
        for record in self:
            record.theme_ids = record.theme_line_ids.theme_id

    def _set_lines(self, lines_field, record_field, records):
        """Keep the lines of records, drop the others, add the new ones last."""
        self.ensure_one()
        lines = self[lines_field]
        new = records - lines[record_field]
        start = max(lines.mapped('sequence'), default=0)
        self[lines_field] = [
            fields.Command.delete(line.id) for line in lines
            if line[record_field] not in records
        ] + [
            fields.Command.create(
                {record_field: record.id, 'sequence': start + 10 * index})
            for index, record in enumerate(new, start=1)
        ]

    def _inverse_layout_ids(self):
        for record in self:
            record._set_lines('layout_line_ids', 'layout_id', record.layout_ids)

    def _inverse_theme_ids(self):
        for record in self:
            record._set_lines('theme_line_ids', 'theme_id', record.theme_ids)

    def _search_layout_ids(self, operator, value):
        return [('layout_line_ids.layout_id', operator, value)]

    def _search_theme_ids(self, operator, value):
        return [('theme_line_ids.theme_id', operator, value)]

    # ------------------------------------------------------------------
    # Configuration of the photo app
    # ------------------------------------------------------------------

    @api.constrains('cfg_title_font_color', 'cfg_color_button', 'cfg_bg_button',
                    'cfg_cell_theme_font_color')
    def _check_colors(self):
        for record in self:
            for name in ('cfg_title_font_color', 'cfg_color_button', 'cfg_bg_button',
                         'cfg_cell_theme_font_color'):
                color = record[name]
                # The photo app stops on a color it cannot read
                if color and not re.fullmatch(
                        r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})', color):
                    raise ValidationError(
                        _('Not a color code: %s. Write colors as #RRGGBB.', color))

    @api.depends(
        'cfg_is_display_layout_description', 'cfg_is_hide_label_theme',
        'cfg_payment_method_id', 'cfg_branch', 'cfg_api_create_qrcode',
        'cfg_api_check_transaction', 'cfg_waiting_payment',
        'cfg_title_font_color', 'cfg_color_button', 'cfg_bg_button', 'cfg_cell_theme_font_color',
        'cfg_url_ads', 'cfg_image_urls',
    )
    def _compute_config_photo_app(self):
        for record in self:
            config = {}
            # Text/bool fields. The app reads every value as text.
            for key, field_name in self._CONFIG_TEXT_MAP.items():
                val = record[field_name]
                if key in self._BOOL_CONFIG_KEYS:
                    config[key] = 'true' if val else 'false'
                elif val:
                    config[key] = val
            s3_urls = record.cfg_image_urls or {}
            for key, field_name in self._CONFIG_IMAGE_MAP.items():
                url = record._app_image_url(field_name, s3_urls.get(key))
                if url:
                    config[key] = url
            # sudo: the booth's staff need not have access to the payment method
            pm = record.sudo().cfg_payment_method_id
            if pm:
                config['bank_account_name'] = pm.acb_beneficiary_name or pm.name or ''
                config['bank_account_number'] = pm.acb_account_number or pm.provider_account_id or ''
                config['bank_account_prefix'] = pm.prefix or ''
                config['payment_gateway'] = (
                    'acb_pay' if pm.payment_provider == 'acbpay' else pm.payment_provider)
            create_url = record.cfg_api_create_qrcode or (pm and f'{pm.api_base_url}/create')
            check_url = record.cfg_api_check_transaction or (pm and f'{pm.api_base_url}/confirm')
            if create_url:
                config['api_create_qrcode'] = create_url
            if check_url:
                config['api_check_transaction'] = check_url
            if record.cfg_branch:
                config['branch_category'] = record.cfg_branch
            record.config_photo_app = config

    def _app_image_url(self, image_field, external_url=None):
        self.ensure_one()
        return app_image_url(self, image_field, external_url)

    def _upload_cfg_images_to_s3(self, vals):
        """Upload the pictures of vals to S3.

        Returns {config key: URL, or None when the picture is removed or could
        not be uploaded (the booth then uses the one kept in Odoo)}.
        """
        image_keys = [
            key for key, field_name in self._CONFIG_IMAGE_MAP.items()
            if field_name in vals]
        if not image_keys:
            return {}
        from odoo.addons.isd_photobooth.services import PhotoboothS3Service
        s3 = PhotoboothS3Service(self.env)
        configured = s3.is_configured()
        urls = {}
        for key in image_keys:
            data = vals[self._CONFIG_IMAGE_MAP[key]]
            urls[key] = None
            if not data or not configured:
                continue
            try:
                if isinstance(data, str):
                    data = base64.b64decode(data)
                urls[key] = s3.upload_asset(data, f'{key}.png', 'image/png')
            except Exception:
                _logger.exception('S3 upload failed for config picture %s', key)
        return urls

    @staticmethod
    def _merge_urls(current, changes):
        merged = {**(current or {}), **changes}
        return {key: url for key, url in merged.items() if url}

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('code'):
                vals['code'] = self._generate_code()
            urls = self._upload_cfg_images_to_s3(vals)
            if urls:
                vals['cfg_image_urls'] = self._merge_urls(vals.get('cfg_image_urls'), urls)
        return super().create(vals_list)

    def write(self, vals):
        if set(vals) - _RUNTIME_FIELDS:
            vals = {**vals, 'last_meta_updated_at': fields.Datetime.now()}
        urls = self._upload_cfg_images_to_s3(vals)
        if not urls:
            return super().write(vals)
        # Every booth keeps the pictures that are not being changed
        for record in self:
            super(IsdPhotobooth, record).write({
                **vals, 'cfg_image_urls': self._merge_urls(record.cfg_image_urls, urls)})
        return True

    def _audit_trigger_fields(self):
        return set(self._fields) - {
            'hardware_health_data', 'printer_paper_count', 'last_meta_updated_at',
            'last_ping_at', 'app_token_hash'}

    def _touch_meta(self):
        """Tell the photo app that what it downloads has changed."""
        if self:
            self.sudo().write({'last_meta_updated_at': fields.Datetime.now()})

    @staticmethod
    def _generate_code():
        return uuid.uuid4().hex[:12].upper()

    def action_reset_installation(self):
        """Let the code be typed on a machine again."""
        self.write({'status': 'not_yet'})

    def action_clone(self):
        self.ensure_one()
        new = self.copy({'name': _('%s (Copy)', self.name)})
        for layout_type in self.layout_system_type_ids:
            layout_type.copy({'photobooth_id': new.id})
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'isd.photobooth',
            'res_id': new.id,
            'view_mode': 'form',
        }

    def action_initialize_default_layouts(self):
        """Copy the layout templates this booth does not have yet.

        The ones it has stay as they are, with the margins tuned for its
        printer.
        """
        self.ensure_one()
        LayoutSystemType = self.env['isd.photobooth.layout.system.type']
        existing = set(self.layout_system_type_ids.mapped('name'))
        missing = LayoutSystemType._ensure_templates().filtered(
            lambda template: template.name not in existing)
        for template in missing:
            template.copy({'photobooth_id': self.id})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success' if missing else 'info',
                'message': _('%s print configs added', len(missing)) if missing
                else _('This booth already has all the layout templates'),
                'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'},
            },
        }

    def action_reset_printer(self):
        self.write({'printer_paper_count': 0})

    def action_soft_delete(self):
        self.write({'deleted_at': fields.Datetime.now(), 'active': False})

    # ------------------------------------------------------------------
    # Photo app (called by the controllers)
    # ------------------------------------------------------------------

    @staticmethod
    def _hash_token(token):
        return hashlib.sha256(token.encode()).hexdigest()

    @api.model
    def _app_install(self, code):
        """Bind a machine to the booth of this code. Returns (booth, token)."""
        booth = self.search([('code', '=', code)], limit=1) if code else self
        if not booth:
            raise AppError('Photo app not found')
        # Two machines typing the code together: only one gets the booth
        booth.lock_for_update()
        if booth.status == 'installed':
            # The photo app compares this very text
            raise AppError('Photo app is already installed')
        token = secrets.token_urlsafe(32)
        booth.write({'status': 'installed', 'app_token_hash': self._hash_token(token)})
        return booth, token

    @api.model
    def _app_authenticate(self, token):
        if not token:
            raise AppError('Token not found', 'permission_error', 403)
        booth = self.search([('app_token_hash', '=', self._hash_token(token))], limit=1)
        if not booth:
            raise AppError('Wrong token!', 'permission_error', 403)
        return booth

    def lock_for_update(self):
        self.env.cr.execute(
            'SELECT id FROM isd_photobooth WHERE id IN %s FOR UPDATE', [tuple(self.ids)])
        self.invalidate_recordset()

    def _app_ping(self, data):
        """Hardware status; printer_paper_count is what was printed since the
        last ping, not a total. Devices the app does not mention stay as is."""
        self.ensure_one()
        vals = {
            'hardware_health_data': {**(self.hardware_health_data or {}), **data},
            'last_ping_at': fields.Datetime.now(),
        }
        if data.get('printer_paper_count'):
            vals['printer_paper_count'] = (
                self.printer_paper_count + data['printer_paper_count'])
        self.write(vals)

    def _app_info(self):
        self.ensure_one()
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'background': None,
            'config_photo_app': self.config_photo_app or {},
            'font_color': self.cfg_title_font_color or DEFAULT_FONT_COLOR,
            'payment_method': self.payment_method or [],
            'download_media_type': self.download_media_type or [],
            'max_prints': self.max_prints,
            'last_meta_updated_at': (
                self.last_meta_updated_at and self.last_meta_updated_at.isoformat() or None),
        }

    def _app_layouts(self):
        self.ensure_one()
        themes = self.theme_ids.filtered('active')
        return [
            layout._to_app_dict(themes) for layout in self.layout_ids.filtered('active')]

    def _app_print_configs(self):
        """The templates and the booth's own types; the app prefers the latter."""
        self.ensure_one()
        return [{
            'id': layout_type.id,
            'name': layout_type.name,
            'isCutted': layout_type.is_cut,
            'isLandscape': layout_type.is_landscape,
            'printHeight': layout_type.print_height,
            'printWidth': layout_type.print_width,
            'actualHeight': layout_type.actual_height,
            'actualWidth': layout_type.actual_width,
            'viewBoxWidth': layout_type.viewbox_width,
            'viewBoxHeight': layout_type.viewbox_height,
            'dpi': layout_type.dpi,
            'print_top': layout_type.print_top,
            'print_left': layout_type.print_left,
            'print_bottom': layout_type.print_bottom,
            'print_right': layout_type.print_right,
            'layout_systems': [{
                'id': system.id,
                'layout_system_type_id': layout_type.id,
                'no': system.sequence,
                'name': system.name or ('rect' if system.is_qr else 'image'),
                'X': system.x,
                'Y': system.y,
                'width': system.width,
                'height': system.height,
                'isQr': system.is_qr,
            } for system in layout_type.layout_system_ids],
            'photo_app_id': layout_type.photobooth_id.id or None,
        } for layout_type in self.env['isd.photobooth.layout.system.type'].search(
            [('photobooth_id', 'in', [False, self.id])], order='id')]

    def _app_layout(self, layout_id):
        layout = self.env['isd.photobooth.layout'].browse(layout_id).exists()
        if not layout:
            raise AppError('Layout not found')
        return layout

    def _app_promo_code(self, code):
        """The promo code, if this booth can use it now."""
        self.ensure_one()
        promo = self.env['isd.photobooth.promo.code'].search([('code', '=', code)], limit=1)
        if not promo or promo.deleted_on or promo.promotion_id.deleted_on:
            raise AppError('Promo code not found')
        if promo.status == 'used':
            raise AppError('Promo code already used')
        if not promo.promotion_id.is_active():
            raise AppError('Promo code not valid for this promotion')
        if not promo.promotion_id.is_valid_for(self):
            raise AppError('Promo code not valid for this group')
        return promo

    def _app_price(self, layout, quantity):
        """Prints are sold in pairs and the price of a layout is for 2."""
        return layout.price * quantity / 2

    def _app_create_payment(self, layout_id, quantity, payment_provider, promo_code=None):
        self.ensure_one()
        layout = self._app_layout(layout_id)
        promo = promo_code and self._app_promo_code(promo_code)
        transaction = self.env['isd.photobooth.transaction'].create({
            'photo_app_id': self.id,
            'layout_id': layout.id,
            'quantity': quantity,
            'price': self._app_price(layout, quantity),
            'payment_provider': payment_provider,
        })
        if promo:
            transaction.apply_promo_code(promo)
        return transaction

    def _app_transaction(self, payment_id, lock=False):
        self.ensure_one()
        transaction = self.env['isd.photobooth.transaction'].browse(payment_id).exists()
        if not transaction or transaction.photo_app_id != self:
            raise AppError('Transaction not found.')
        if lock:
            # Bills arrive faster than answers: each must add to the last
            self.env.cr.execute(
                'SELECT id FROM isd_photobooth_transaction WHERE id = %s FOR UPDATE',
                [transaction.id])
            transaction.invalidate_recordset()
        return transaction

    def _app_pre_confirm(self, payment_id, promo_code=None):
        transaction = self._app_transaction(payment_id, lock=True)
        if promo_code:
            if transaction.promo_code_id:
                raise AppError('Transaction already has a promo code.')
            transaction.apply_promo_code(self._app_promo_code(promo_code))
        return transaction
