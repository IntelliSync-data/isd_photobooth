# -*- coding: utf-8 -*-

import re

from odoo import models, fields, api


def version_key(version):
    """1.4.27 -> [1, 4, 27], so that 1.4.27 is after 1.4.9."""
    return [int((re.findall(r'\d+', part) or [0])[0])
            for part in (version or '').split('.')]


class IsdPhotoboothAppVersion(models.Model):
    _name = 'isd.photobooth.app.version'
    _description = 'Photobooth App Version'
    _order = 'create_date desc'

    version = fields.Char('Version', required=True)
    package_url = fields.Char(
        'Package URL', help='Download URL for app package',
    )
    status = fields.Selection([
        ('enabled', 'Enabled'),
        ('disabled', 'Disabled'),
    ], string='Status', default='enabled', required=True)
    notes = fields.Text('Notes', help='Release notes')

    @api.model
    def _get_update(self, current_version):
        """The newest enabled version, if it is newer than the current one."""
        newest = max(
            self.search([('status', '=', 'enabled')]),
            key=lambda v: version_key(v.version), default=self.browse())
        if newest and version_key(newest.version) > version_key(current_version):
            return newest
        return self.browse()
