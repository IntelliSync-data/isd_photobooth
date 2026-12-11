# -*- coding: utf-8 -*-

from markupsafe import Markup

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

from ..tools import layout_file
from ..tools.sample_layout_types import SAMPLE_LAYOUT_TYPES

_TYPE_FIELDS = (
    'name', 'is_cut', 'is_landscape', 'print_height', 'print_width',
    'actual_height', 'actual_width', 'viewbox_width', 'viewbox_height', 'dpi',
    'print_top', 'print_left', 'print_bottom', 'print_right',
)
_SYSTEM_FIELDS = ('sequence', 'name', 'x', 'y', 'width', 'height', 'is_qr')


class IsdPhotoboothLayoutSystemType(models.Model):
    """The frames and print margins of a layout type.

    Without a photo booth it is a template: new booths copy it, and the photo
    app prints with the templates while the booth has no types of its own.
    """
    _name = 'isd.photobooth.layout.system.type'
    _description = 'Photo Booth Layout System Type (Print Config)'
    _order = 'name'

    name = fields.Char(
        'Name', required=True,
        help='Short code such as 2x2v. The photo app finds the frames of a '
             'layout by this name, so it must equal the layout type.')
    is_cut = fields.Boolean('Is Cut')
    is_landscape = fields.Boolean('Is Landscape')

    # Print dimensions
    print_height = fields.Float('Print Height', default=600)
    print_width = fields.Float('Print Width', default=400)
    actual_height = fields.Float('Actual Height')
    actual_width = fields.Float('Actual Width')

    # ViewBox
    viewbox_width = fields.Float('ViewBox Width')
    viewbox_height = fields.Float('ViewBox Height')

    # DPI
    dpi = fields.Integer('DPI', default=600)

    # Print margins
    print_top = fields.Float('Margin Top')
    print_left = fields.Float('Margin Left')
    print_bottom = fields.Float('Margin Bottom')
    print_right = fields.Float('Margin Right')

    # Relations
    photobooth_id = fields.Many2one(
        'isd.photobooth', string='Photo Booth', ondelete='cascade', index=True
    )
    layout_system_ids = fields.One2many(
        'isd.photobooth.layout.system', 'layout_system_type_id',
        string='Layout Items', copy=True
    )
    photo_count = fields.Integer('Photos', compute='_compute_preview')
    preview = fields.Html('Preview', compute='_compute_preview', sanitize=False)

    @api.constrains('name', 'photobooth_id')
    def _check_unique_name(self):
        for record in self:
            if self.search_count([
                ('name', '=', record.name),
                ('photobooth_id', '=', record.photobooth_id.id),
                ('id', '!=', record.id),
            ], limit=1):
                raise ValidationError(
                    _('There is already a print config named %s here.', record.name))

    @api.depends('viewbox_width', 'viewbox_height', 'layout_system_ids',
                 'layout_system_ids.x', 'layout_system_ids.y',
                 'layout_system_ids.width', 'layout_system_ids.height',
                 'layout_system_ids.is_qr', 'layout_system_ids.sequence')
    def _compute_preview(self):
        """The sheet with its photo frames (blue) and QR square (orange)."""
        for record in self:
            systems = record.layout_system_ids
            record.photo_count = len(systems.filtered(lambda s: not s.is_qr))
            width, height = record.viewbox_width, record.viewbox_height
            if width <= 0 or height <= 0:
                record.preview = False
                continue
            stroke = max(width, height) / 150
            shapes = Markup('').join(
                Markup(
                    '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" '
                    'stroke="%s" stroke-width="%s"/>') % (
                        s.x, s.y, s.width, s.height,
                        '#ffd591' if s.is_qr else '#bae0ff',
                        '#fa8c16' if s.is_qr else '#1677ff', stroke)
                + (Markup('') if s.is_qr else Markup(
                    '<text x="%s" y="%s" font-size="%s" text-anchor="middle" '
                    'dominant-baseline="central" fill="#1677ff">%s</text>') % (
                        s.x + s.width / 2, s.y + s.height / 2,
                        min(s.width, s.height) / 3, s.sequence))
                for s in systems)
            record.preview = Markup(
                '<svg viewBox="0 0 %s %s" height="260" width="%s">'
                '<rect width="%s" height="%s" fill="#f0f0f0" stroke="#bfbfbf" '
                'stroke-width="%s"/>%s</svg>') % (
                    width, height, 260 * width / height, width, height, stroke, shapes)

    # ------------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------------

    def _to_values(self):
        self.ensure_one()
        values = {name: self[name] for name in _TYPE_FIELDS}
        values['systems'] = [
            {name: system[name] for name in _SYSTEM_FIELDS}
            for system in self.layout_system_ids
        ]
        return values

    @staticmethod
    def _to_vals(values, **extra):
        """Record values of what read_layout_file / _to_values give."""
        vals = {name: values[name] for name in _TYPE_FIELDS}
        vals['layout_system_ids'] = [fields.Command.clear()] + [
            fields.Command.create(system) for system in values['systems']]
        return {**vals, **extra}

    @api.model
    def _save_templates(self, layouts):
        """Create the templates, or replace the ones with the same name.

        Returns (created, replaced) counts.
        """
        names = [layout['name'] for layout in layouts]
        repeated = sorted({n for n in names if names.count(n) > 1})
        if repeated:
            raise UserError(_('Repeated layout names: %s', ', '.join(repeated)))
        existing = {
            t.name: t for t in self.search(
                [('photobooth_id', '=', False), ('name', 'in', names)])
        }
        for layout in layouts:
            vals = self._to_vals(layout)
            if layout['name'] in existing:
                existing[layout['name']].write(vals)
            else:
                self.create(vals)
        return len(layouts) - len(existing), len(existing)

    @api.model
    def action_load_samples(self):
        """Create the sample templates; same names go back to the sample."""
        created, replaced = self._save_templates(SAMPLE_LAYOUT_TYPES)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'message': _('%(created)s templates created, %(replaced)s reset',
                             created=created, replaced=replaced),
                'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'},
            },
        }

    @api.model
    def _ensure_templates(self):
        templates = self.search([('photobooth_id', '=', False)])
        if not templates:
            self._save_templates(SAMPLE_LAYOUT_TYPES)
            templates = self.search([('photobooth_id', '=', False)])
        return templates

    def action_export(self):
        """Download as an isd_layout_builder export."""
        return {
            'type': 'ir.actions.act_url',
            'url': '/isd_photobooth/layout_templates/export?ids=%s' % ','.join(
                map(str, self.ids)),
            'target': 'download',
        }

    def _export_dicts(self):
        return [layout_file.to_file_dict(t._to_values()) for t in self]

    def _layout_defaults(self):
        """What a layout of this type should have: frame and paper."""
        self.ensure_one()
        ratio = layout_file.frame_ratio_of(self._to_values()['systems'])
        vals = {}
        if ratio:
            vals['frame_type'] = layout_file.frame_type_of(ratio)
            vals['frame_ratio'] = ratio
        if self.viewbox_width > 0 and self.viewbox_height > 0:
            vals['paper_size'] = layout_file.paper_size_of(
                self.viewbox_width, self.viewbox_height)
        return vals


class IsdPhotoboothLayoutSystem(models.Model):
    _name = 'isd.photobooth.layout.system'
    _description = 'Photo Booth Layout System Item'
    _order = 'sequence, id'

    layout_system_type_id = fields.Many2one(
        'isd.photobooth.layout.system.type', string='Layout System Type',
        required=True, ondelete='cascade', index=True
    )
    sequence = fields.Integer(
        'No.', default=1, help='Number of the photo that goes in this frame')
    name = fields.Char('Name', default='image')
    x = fields.Float('X Position')
    y = fields.Float('Y Position')
    width = fields.Float('Width')
    height = fields.Float('Height')
    is_qr = fields.Boolean('Is QR Code')
