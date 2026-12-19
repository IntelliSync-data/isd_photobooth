# -*- coding: utf-8 -*-

import inspect
import uuid
from datetime import timedelta

from markupsafe import Markup, escape

from odoo import models, fields, api, _

from ..services.s3_service import MEDIA_LIFETIME, PhotoboothS3Service
from ..tools.app_error import AppError

# Folder of the photos in the local storage of ISD Media
MEDIA_FOLDER = 'isd_photobooth'


class IsdPhotoboothTransaction(models.Model):
    _name = 'isd.photobooth.transaction'
    _inherit = 'isd.photobooth.audit.mixin'
    _description = 'Photo Booth Transaction'
    _order = 'date desc'
    _rec_name = 'transaction_id'
    _audit_fields = (
        'price', 'real_price', 'quantity', 'status', 'payment_provider', 'date',
        'deleted_on',
    )

    transaction_id = fields.Char(
        'Transaction ID', readonly=True, copy=False, index=True,
    )
    photo_app_id = fields.Many2one(
        'isd.photobooth', string='Photo Booth',
        required=True, ondelete='restrict',
    )
    layout_id = fields.Many2one(
        'isd.photobooth.layout', string='Layout',
        ondelete='set null',
    )
    price = fields.Float('Price', digits=(10, 2))
    real_price = fields.Float('Real Price', digits=(10, 2), help='Actual amount received (accumulated)')
    quantity = fields.Integer('Quantity', default=1)
    status = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
    ], string='Status', default='draft', required=True)
    date = fields.Datetime('Date', default=fields.Datetime.now, required=True)
    payment_provider = fields.Selection([
        ('cash', 'Cash'),
        ('free', 'Free'),
        ('topup', 'Top Up'),
        ('transfer', 'Transfer'),
        ('fix', 'Fix'),
        ('promotion', 'Promotion'),
    ], string='Payment Provider')
    medias = fields.Json('Medias', help='List of media URLs')
    medias_html = fields.Html(
        'Photos and Video', compute='_compute_medias_html', sanitize=False)
    medias_expired_at = fields.Datetime('Medias Expired At')
    promotion_code = fields.Char('Promotion Code')
    promo_code_id = fields.Many2one(
        'isd.photobooth.promo.code', string='Promo Code',
        ondelete='set null',
    )
    deleted_on = fields.Datetime('Deleted On', readonly=True, copy=False)
    active = fields.Boolean('Active', default=True)

    # Related field for record rules
    group_id = fields.Many2one(
        related='photo_app_id.group_id', string='Group',
        store=True, readonly=True,
    )

    _sql_constraints = [
        ('unique_transaction_id', 'UNIQUE(transaction_id)',
         'Transaction ID must be unique.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('transaction_id'):
                vals['transaction_id'] = self._generate_transaction_id()
        return super().create(vals_list)

    @staticmethod
    def _generate_transaction_id():
        return uuid.uuid4().hex[:16].upper()

    def set_active(self):
        """Set transaction status to active, and use up its promo code."""
        self.ensure_one()
        if self.status == 'active':
            return
        self.write({'status': 'active'})
        if self.promo_code_id.status == 'unused':
            self.promo_code_id.sudo().set_used()

    def apply_promo_code(self, promo):
        """Take the promotion off the price.

        The code stays unused until the transaction is paid, so a customer who
        walks away does not lose it.
        """
        self.ensure_one()
        self.write({
            'promotion_code': promo.code,
            'promo_code_id': promo.id,
            'price': self.price - promo.promotion_id.get_price_off(self.price),
        })

    def confirm_payment(self, payment_provider, amount):
        """Add money received. The app calls it for every bill, then once more
        with 0 when the customer goes on, so it also takes active ones."""
        self.ensure_one()
        self.write({
            'payment_provider': payment_provider,
            'real_price': self.real_price + (amount or 0.0),
        })
        self.check_and_set_active()

    @api.depends('medias')
    def _compute_medias_html(self):
        """The links of medias, with a small picture for the photos."""
        for record in self:
            items = []
            for url in record.medias or []:
                if not isinstance(url, str) or not url.startswith(('http://', 'https://', '/')):
                    continue
                link = escape(url)
                name = escape(url.rsplit('/', 1)[-1])
                if name.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.gif')):
                    preview = (f'<img src="{link}" alt="{name}" loading="lazy" '
                               f'style="max-height:120px;max-width:180px" class="me-2 border"/>')
                else:
                    preview = '<i class="fa fa-film fa-2x me-2"/>'
                items.append(f'<a href="{link}" target="_blank" rel="noopener" '
                             f'class="d-inline-flex align-items-center me-3 mb-2">{preview}{name}</a>')
            record.medias_html = Markup(''.join(items)) if items else False

    def _upload_medias(self, files):
        """Store the photos and video (werkzeug files) of the customer.

        They replace the ones already there: the photo app sends everything
        again when it did not get an answer.
        """
        self.ensure_one()
        contents = [
            (data, file.filename, file.content_type or 'application/octet-stream')
            for file in files for data in [file.read()] if data
        ]
        if not contents:
            raise AppError('No file provided')
        self.write({
            'medias': self._store_medias(contents),
            'medias_expired_at': fields.Datetime.now() + timedelta(seconds=MEDIA_LIFETIME),
        })

    def _store_medias(self, contents):
        """Keep [(data, name, mime type)] and return their links, in order.

        S3 first: the one of the photo booth settings, else the one of ISD
        Media. Without S3, the files go to the local storage of ISD Media when
        it is installed.
        """
        s3 = PhotoboothS3Service(self.env)
        if s3.is_configured():
            return s3.upload_transaction_medias(contents)
        local = self._media_local_storage()
        if local is None:
            raise AppError(
                'Nowhere to keep the photos: set up S3 in the PhotoBooth settings, '
                'or install ISD Media', 'STORAGE_NOT_CONFIGURED', 500)
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '').rstrip('/')
        # In their own folder, which ISD Media empties after the days of its rule
        folder = {}
        if 'prefix' in inspect.signature(local.upload).parameters:  # older ISD Media: no folders
            folder = {'prefix': MEDIA_FOLDER}
            if 'isd.media.cleanup.rule' in self.env:
                self.env['isd.media.cleanup.rule']._ensure_rule(
                    MEDIA_FOLDER, MEDIA_LIFETIME // 86400)
        return [
            base_url + local.get_url(local.upload(data, name, mime_type, **folder))
            for data, name, mime_type in contents
        ]

    def _media_local_storage(self):
        """The local storage of ISD Media, or None when it is not installed."""
        if 'isd.media' not in self.env:
            return None
        from odoo.addons.isd_media.storage import get_storage_provider
        return get_storage_provider('local', self.env)

    def _get_download_url(self):
        """What the QR code on the print opens."""
        self.ensure_one()
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        return f'{base_url}/photo-download/{self.transaction_id}'

    def is_media_expired(self):
        """Check if media URLs have expired."""
        self.ensure_one()
        if not self.medias_expired_at:
            return False
        return fields.Datetime.now() > self.medias_expired_at

    def check_and_set_active(self):
        """A transaction counts from the first money in it, or when there is
        nothing to pay. A top-up is taken by the staff, so it always counts."""
        self.ensure_one()
        if (self.payment_provider == 'topup' or self.real_price > 0
                or self.real_price >= self.price):
            self.set_active()
        return self.status == 'active'

    def action_soft_delete(self):
        """Soft delete the transaction."""
        self.write({
            'deleted_on': fields.Datetime.now(),
            'active': False,
        })
