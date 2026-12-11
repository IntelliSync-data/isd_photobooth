# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from .isd_photobooth_layout import APP_FRAMES
from .s3_image_mixin import upload_binary_fields_to_s3

_S3_FIELDS = {'image': 'image_url'}


class IsdPhotoboothBackground(models.Model):
    _name = 'isd.photobooth.background'
    _inherit = 'isd.photobooth.asset.mixin'
    _description = 'Photo Booth Background Layout'
    _order = 'id desc'

    name = fields.Char('Name', compute='_compute_name', store=True)
    frame_type = fields.Selection([
        ('3_2', 'Horizontal (3:2)'),
        ('2_3', 'Vertical (2:3)'),
        ('1_1', 'Square (1:1)'),
    ], string='Frame Type', required=True)
    image = fields.Binary('Image', attachment=True)
    image_filename = fields.Char('Image Filename')
    image_url = fields.Char('Image URL', help='External image URL (alternative to upload)')
    active = fields.Boolean('Active', default=True)

    def _get_photobooths(self):
        domain = [('bg_layout_ids', 'in', self.ids)]
        layouts = self.env['isd.photobooth.layout'].sudo().search(domain)
        layouts |= self.env['isd.photobooth.layout.theme'].sudo().search(domain).layout_id
        return layouts._get_photobooths()

    def _to_app_list(self):
        # Oldest first, as the photo app has always shown them
        return [{
            'id': background.id,
            'frame_type': APP_FRAMES[background.frame_type][0],
            'image_url': background._app_image_url('image', 'image_url'),
        } for background in self.sorted('id')]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            upload_binary_fields_to_s3(self.env, vals, _S3_FIELDS)
        return super().create(vals_list)

    def write(self, vals):
        upload_binary_fields_to_s3(self.env, vals, _S3_FIELDS)
        return super().write(vals)

    @api.depends('frame_type', 'image_filename')
    def _compute_name(self):
        for record in self:
            fname = record.image_filename or ''
            ftype = dict(self._fields['frame_type'].selection).get(record.frame_type, '')
            record.name = f"{ftype} - {fname}" if fname else ftype
