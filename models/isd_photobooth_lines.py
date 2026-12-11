# -*- coding: utf-8 -*-
"""Layouts and themes of a booth, in the order the photo app shows them."""

from odoo import models, fields


class IsdPhotoboothLayoutLine(models.Model):
    _name = 'isd.photobooth.layout.line'
    _description = 'Photo Booth Layout of a Booth'
    _order = 'sequence, id'

    photobooth_id = fields.Many2one(
        'isd.photobooth', string='Photo Booth', required=True,
        ondelete='cascade', index=True)
    layout_id = fields.Many2one(
        'isd.photobooth.layout', string='Layout', required=True,
        ondelete='cascade', index=True)
    sequence = fields.Integer('Sequence', default=10)

    image_url = fields.Char(related='layout_id.image_url')
    frame_type = fields.Selection(related='layout_id.frame_type')
    layout_type = fields.Selection(related='layout_id.layout_type')
    price = fields.Float(related='layout_id.price')

    _sql_constraints = [
        ('unique_layout', 'UNIQUE(photobooth_id, layout_id)',
         'This booth already has this layout.'),
    ]


class IsdPhotoboothThemeLine(models.Model):
    _name = 'isd.photobooth.theme.line'
    _description = 'Photo Booth Theme of a Booth'
    _order = 'sequence, id'

    photobooth_id = fields.Many2one(
        'isd.photobooth', string='Photo Booth', required=True,
        ondelete='cascade', index=True)
    theme_id = fields.Many2one(
        'isd.photobooth.theme', string='Theme', required=True,
        ondelete='cascade', index=True)
    sequence = fields.Integer('Sequence', default=10)

    background_url = fields.Char(related='theme_id.background_url')

    _sql_constraints = [
        ('unique_theme', 'UNIQUE(photobooth_id, theme_id)',
         'This booth already has this theme.'),
    ]
