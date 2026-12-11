# -*- coding: utf-8 -*-

import re

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

from ..tools import layout_file
from ..tools.sample_layout_types import SAMPLE_LAYOUT_TYPES
from .s3_image_mixin import upload_binary_fields_to_s3

_S3_FIELDS = {'image': 'image_url'}

# frame_type -> (frame_type, frame_ratio) of the photo app
APP_FRAMES = {
    '3_2': ('horizontal', '3:2'),
    '2_3': ('vertical', '2:3'),
    '1_1': ('1:1', '1:1'),
}


class IsdPhotoboothLayout(models.Model):
    _name = 'isd.photobooth.layout'
    _inherit = 'isd.photobooth.asset.mixin'
    _description = 'Photo Booth Layout'
    _order = 'name'

    name = fields.Char('Name', required=True)
    description = fields.Text('Description')
    price = fields.Float(
        'Price', digits=(10, 2),
        help='Price of 2 prints: the photo app sells prints in pairs')
    image = fields.Binary('Image', attachment=True)
    image_filename = fields.Char('Image Filename')
    image_url = fields.Char('Image URL', help='External image URL')

    frame_type = fields.Selection([
        ('3_2', 'Horizontal (3:2)'),
        ('2_3', 'Vertical (2:3)'),
        ('1_1', 'Square (1:1)'),
    ], string='Frame Type', required=True)
    frame_ratio = fields.Char(
        'Frame Ratio',
        help='Width:height of the photos, e.g. 4:3. The photo app crops to it. '
             'Leave empty for the ratio of the frame type.')

    layout_type = fields.Selection(
        '_selection_layout_type', string='Layout Type',
        help='Name of the print config with the frames of this layout')

    bg_color = fields.Json('Background Colors', help='List of hex color codes')
    bg_color_text = fields.Char(
        'Background Color Codes', compute='_compute_bg_color_text',
        inverse='_inverse_bg_color_text',
        help='Colors the customer can choose, e.g. #FFFFFF, #F7C6D9')
    paper_size = fields.Selection([
        ('6x4', '6x4 (152mm x 102mm)'),
        ('4x6', '4x6 (102mm x 152mm)'),
        ('6x2', '6x2 (152mm x 51mm)'),
        ('2x6', '2x6 (51mm x 152mm)'),
    ], string='Paper Size')
    active = fields.Boolean('Active', default=True)

    bg_layout_ids = fields.Many2many(
        'isd.photobooth.background', 'isd_photobooth_layout_bg_rel',
        'layout_id', 'bg_layout_id',
        string='Background Layouts'
    )
    layout_theme_ids = fields.One2many(
        'isd.photobooth.layout.theme', 'layout_id', string='Layout Themes',
        copy=True
    )
    photobooth_line_ids = fields.One2many(
        'isd.photobooth.layout.line', 'layout_id', string='Photo Booths')

    @api.model
    def _selection_layout_type(self):
        """The templates, the samples, and whatever layouts already use."""
        names = {sample['name'] for sample in SAMPLE_LAYOUT_TYPES}
        names.update(self.env['isd.photobooth.layout.system.type'].sudo().search(
            [('photobooth_id', '=', False)]).mapped('name'))
        self.env.cr.execute(
            "SELECT DISTINCT layout_type FROM isd_photobooth_layout"
            " WHERE layout_type IS NOT NULL")
        names.update(name for name, in self.env.cr.fetchall())
        return [(name, name) for name in sorted(names)]

    @api.depends('bg_color')
    def _compute_bg_color_text(self):
        for record in self:
            record.bg_color_text = ', '.join(record.bg_color or [])

    def _inverse_bg_color_text(self):
        for record in self:
            colors = [c for c in re.split(r'[\s,;]+', record.bg_color_text or '') if c]
            # The photo app stops on a color it cannot read
            wrong = [c for c in colors if not re.fullmatch(
                r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})', c)]
            if wrong:
                raise ValidationError(
                    _('Not a color code: %s. Write colors as #RRGGBB.', ', '.join(wrong)))
            record.bg_color = colors

    @api.constrains('frame_ratio')
    def _check_frame_ratio(self):
        for record in self:
            if record.frame_ratio and not layout_file.parse_ratio(record.frame_ratio):
                raise ValidationError(_('Write the frame ratio as width:height, e.g. 3:2.'))

    @api.onchange('layout_type')
    def _onchange_layout_type(self):
        template = self.env['isd.photobooth.layout.system.type'].search([
            ('photobooth_id', '=', False), ('name', '=', self.layout_type)], limit=1)
        if self.layout_type and template:
            self.update(template._layout_defaults())

    def _get_photobooths(self):
        return self.sudo().photobooth_line_ids.photobooth_id

    def _to_app_dict(self, themes):
        """The layout as the photo app reads it; themes are the booth's."""
        self.ensure_one()
        frame_type, frame_ratio = APP_FRAMES[self.frame_type]
        by_theme = {line.theme_id: line for line in self.layout_theme_ids}
        return {
            'id': self.id,
            'name': self.name,
            'image_url': self._app_image_url('image', 'image_url') or '',
            'frame_type': frame_type,
            'layout_type': self.layout_type or None,
            'price': self.price,
            'bg_color': self.bg_color or [],
            'bg_layouts': self.bg_layout_ids._to_app_list(),
            'paper_size': self.paper_size or None,
            'frame_ratio': (self.frame_ratio or frame_ratio).replace(' ', ''),
            'description': self.description or None,
            'themes': [{
                'id': by_theme[theme].id,
                'theme_type': {
                    'id': theme.id,
                    'name': theme.name,
                    'background': theme._app_image_url('background', 'background_url'),
                },
                'bg_layouts': by_theme[theme].bg_layout_ids._to_app_list(),
            } for theme in themes if theme in by_theme],
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            upload_binary_fields_to_s3(self.env, vals, _S3_FIELDS)
        return super().create(vals_list)

    def write(self, vals):
        upload_binary_fields_to_s3(self.env, vals, _S3_FIELDS)
        return super().write(vals)

    def action_clone(self):
        self.ensure_one()
        new = self.copy({
            'name': _('%s (Copy)') % self.name,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'isd.photobooth.layout',
            'res_id': new.id,
            'view_mode': 'form',
        }
