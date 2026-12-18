# -*- coding: utf-8 -*-

from odoo import _, api, fields, models

from ..tools import test_data


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # S3 Storage — falls back to isd_media.s3_* params when empty
    photobooth_s3_bucket_name = fields.Char('S3 Bucket Name')
    photobooth_s3_region = fields.Char('S3 Region')
    photobooth_s3_access_key = fields.Char('S3 Access Key')
    photobooth_s3_secret_key = fields.Char('S3 Secret Key')
    photobooth_s3_endpoint_url = fields.Char('S3 Endpoint URL')
    photobooth_s3_public_base_url = fields.Char('S3 Public Base URL')
    photobooth_s3_use_ssl = fields.Boolean('Use SSL', default=True)

    @api.model
    def get_values(self):
        res = super().get_values()
        ICP = self.env['ir.config_parameter'].sudo()
        res.update(
            photobooth_s3_bucket_name=ICP.get_param('isd_photobooth.s3_bucket_name', ''),
            photobooth_s3_region=ICP.get_param('isd_photobooth.s3_region', ''),
            photobooth_s3_access_key=ICP.get_param('isd_photobooth.s3_access_key', ''),
            photobooth_s3_secret_key=ICP.get_param('isd_photobooth.s3_secret_key', ''),
            photobooth_s3_endpoint_url=ICP.get_param('isd_photobooth.s3_endpoint_url', ''),
            photobooth_s3_public_base_url=ICP.get_param('isd_photobooth.s3_public_base_url', ''),
            photobooth_s3_use_ssl=ICP.get_param('isd_photobooth.s3_use_ssl', 'True') == 'True',
        )
        return res

    def set_values(self):
        super().set_values()
        ICP = self.env['ir.config_parameter'].sudo()
        ICP.set_param('isd_photobooth.s3_bucket_name', self.photobooth_s3_bucket_name or '')
        ICP.set_param('isd_photobooth.s3_region', self.photobooth_s3_region or '')
        ICP.set_param('isd_photobooth.s3_access_key', self.photobooth_s3_access_key or '')
        ICP.set_param('isd_photobooth.s3_secret_key', self.photobooth_s3_secret_key or '')
        ICP.set_param('isd_photobooth.s3_endpoint_url', self.photobooth_s3_endpoint_url or '')
        ICP.set_param('isd_photobooth.s3_public_base_url', self.photobooth_s3_public_base_url or '')
        ICP.set_param('isd_photobooth.s3_use_ssl', str(self.photobooth_s3_use_ssl))

    # ------------------------------------------------------------------
    # Test data
    # ------------------------------------------------------------------

    def action_photobooth_create_test_data(self):
        self.env.user._is_system() or self._raise_not_admin()
        booth = test_data.create_test_data(self.env)
        return self._photobooth_notify(
            _('Test booth ready. Type the code %(code)s in the photo app. '
              '%(layouts)s layouts, %(themes)s themes; promo codes %(first)s to '
              '%(last)s take 100%% off, once each.',
              code=booth.code, layouts=len(booth.layout_ids), themes=len(booth.theme_ids),
              first=test_data.PROMO_CODES[0], last=test_data.PROMO_CODES[-1]),
            'success', sticky=True)

    def action_photobooth_delete_test_data(self):
        self.env.user._is_system() or self._raise_not_admin()
        test_data.delete_test_data(self.env)
        return self._photobooth_notify(_('Test data deleted.'), 'info')

    def _raise_not_admin(self):
        from odoo.exceptions import AccessError
        raise AccessError(_('Only administrators can do this.'))

    @staticmethod
    def _photobooth_notify(message, kind, sticky=False):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {'message': message, 'type': kind, 'sticky': sticky},
        }
