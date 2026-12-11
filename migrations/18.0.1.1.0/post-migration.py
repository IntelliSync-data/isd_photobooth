# -*- coding: utf-8 -*-
import logging

from odoo import SUPERUSER_ID, api
from odoo.tools.sql import table_exists

from odoo.addons.isd_photobooth.tools.sample_layout_types import SAMPLE_LAYOUT_TYPES

_logger = logging.getLogger(__name__)

# The default print configs used to have a label for name, which the photo app
# cannot match with a layout, and made-up sizes in pixels
OLD_NAMES = {
    '2x2 Vertical': '2x2v', '2x2 Horizontal': '2x2h', '1x4 Horizontal': '1x4h',
    '3x1 Horizontal': '3x1h', '2x4 Horizontal': '2x4h', '1vs3 Horizontal': '1vs3h',
    '1x1 Vertical': '1x1v', '1x2 Vertical': '1x2v', '2x3 Square': '2x3square',
    '1x3 Square': '1x3square',
}
OLD_VIEWBOX_MIN = 600


def _fill_lines(cr, record, table):
    """The layouts and themes of a booth now have an order: start by name, the
    order they were shown in."""
    relation = f'isd_photobooth_{record}_rel'
    if not table_exists(cr, relation):
        return
    cr.execute(f"""
        INSERT INTO isd_photobooth_{record}_line
            (photobooth_id, {record}_id, sequence, create_uid, write_uid, create_date, write_date)
        SELECT rel.photobooth_id, rel.{record}_id,
               10 * row_number() OVER (PARTITION BY rel.photobooth_id ORDER BY r.name, r.id),
               1, 1, now() AT TIME ZONE 'UTC', now() AT TIME ZONE 'UTC'
          FROM {relation} rel
          JOIN {table} r ON r.id = rel.{record}_id
        ON CONFLICT DO NOTHING
    """)
    _logger.info('isd_photobooth: %s %s lines', cr.rowcount, record)


def migrate(cr, version):
    _fill_lines(cr, 'layout', 'isd_photobooth_layout')
    _fill_lines(cr, 'theme', 'isd_photobooth_theme')
    cr.execute("""
        UPDATE isd_photobooth SET last_meta_updated_at = now() AT TIME ZONE 'UTC'
    """)

    env = api.Environment(cr, SUPERUSER_ID, {})
    LayoutType = env['isd.photobooth.layout.system.type']
    samples = {sample['name']: sample for sample in SAMPLE_LAYOUT_TYPES}
    for old_name, name in OLD_NAMES.items():
        for layout_type in LayoutType.search([('name', '=', old_name)]):
            if LayoutType.search_count([
                ('name', '=', name),
                ('photobooth_id', '=', layout_type.photobooth_id.id),
            ]):
                continue
            if layout_type.viewbox_width >= OLD_VIEWBOX_MIN:
                layout_type.write(LayoutType._to_vals(samples[name]))
            else:
                # Somebody already set real sizes: keep them
                layout_type.name = name
    LayoutType._ensure_templates()
