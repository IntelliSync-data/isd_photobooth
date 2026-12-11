# -*- coding: utf-8 -*-

from odoo import models, fields, _
from odoo.exceptions import UserError

from ..tools.layout_file import LayoutFileError, read_layout_file


class IsdPhotoboothLayoutImport(models.TransientModel):
    _name = 'isd.photobooth.layout.import'
    _description = 'Import Photo Booth Layout Templates'

    attachment_ids = fields.Many2many(
        'ir.attachment', string='Files', required=True,
        help='JSON or SVG files exported from ISD Layout Builder or PhotoApp')

    def action_import(self):
        """All the files go in together, or none."""
        self.ensure_one()
        layouts = []
        for attachment in self.attachment_ids:
            try:
                layouts += read_layout_file(attachment.name, attachment.raw or b'')
            except LayoutFileError as error:
                raise UserError(str(error))
        created, replaced = self.env[
            'isd.photobooth.layout.system.type']._save_templates(layouts)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'message': _('%(created)s templates created, %(replaced)s replaced',
                             created=created, replaced=replaced),
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
