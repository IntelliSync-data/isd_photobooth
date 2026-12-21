# -*- coding: utf-8 -*-
"""What the records the photo app downloads have in common."""

import datetime
import hashlib
import hmac
import mimetypes

from odoo import models, fields, api


class IsdPhotoboothAssetMixin(models.AbstractModel):
    """A record the photo app downloads: a change reaches the booths using it.

    The app compares last_meta_updated_at with the one it saved and downloads
    the pictures again only when it moved.
    """
    _name = 'isd.photobooth.asset.mixin'
    _description = 'Photo Booth Asset'

    def _get_photobooths(self):
        """The booths that show these records."""
        raise NotImplementedError

    def _touch_photobooths(self):
        self._get_photobooths()._touch_meta()

    def write(self, vals):
        # Before and after: a theme moved to another layout concerns both
        self._touch_photobooths()
        result = super().write(vals)
        self._touch_photobooths()
        return result

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._touch_photobooths()
        return records

    def unlink(self):
        self._touch_photobooths()
        return super().unlink()

    def _app_image_url(self, image_field, url_field=None):
        return app_image_url(self, image_field, url_field and self[url_field])


class IsdPhotoboothAuditMixin(models.AbstractModel):
    """Records the changes of _audit_fields in the audit log."""
    _name = 'isd.photobooth.audit.mixin'
    _description = 'Photo Booth Audited Record'

    _audit_fields = ()

    def _audit_state(self):
        self.ensure_one()
        state = {}
        for name in self._audit_fields:
            field = self._fields[name]
            value = self[name]
            if field.type == 'many2one':
                value = value.id or None
            elif isinstance(value, datetime.datetime):
                value = fields.Datetime.to_string(value)
            elif value is False and field.type != 'boolean':
                value = None
            state[name] = value
        return state

    def _audit_log(self, action, previous, current):
        changes = {
            name: {'old': (previous or {}).get(name), 'new': (current or {}).get(name)}
            for name in self._audit_fields
            if (previous or {}).get(name) != (current or {}).get(name)
        }
        if not changes:
            return
        from_app = self.env.context.get('photobooth_app')
        self.env['isd.photobooth.audit.log'].log_change(
            self._name, self.id, action,
            {'previous_state': previous, 'current_state': current, 'changes': changes},
            source='photobooth' if from_app else 'portal',
            user_id=None if from_app else self.env.uid,
        )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            record._audit_log('create', None, record._audit_state())
        return records

    def write(self, vals):
        if not set(vals) & self._audit_trigger_fields():
            return super().write(vals)
        before = {record.id: record._audit_state() for record in self}
        result = super().write(vals)
        for record in self:
            record._audit_log('update', before[record.id], record._audit_state())
        return result

    def _audit_trigger_fields(self):
        """Fields whose write may change an audited one."""
        return set(self._audit_fields)

    def unlink(self):
        for record in self:
            record._audit_log('delete', record._audit_state(), None)
        return super().unlink()


def image_signature(env, attachment):
    """Proves the link was made here, for that very picture."""
    secret = env['ir.config_parameter'].sudo().get_param('database.secret')
    return hmac.new(
        secret.encode(), f'{attachment.id}:{attachment.checksum}'.encode(),
        hashlib.sha256).hexdigest()[:32]


def app_image_url(record, image_field, external_url=None):
    """Where the photo app downloads a picture, None when there is none.

    The external (S3) address when the record has one. Otherwise the picture
    is in Odoo and the app has no Odoo account, so it gets a signed link. The
    app saves pictures by the last part of the address: it must be unique, and
    change with the picture.
    """
    if external_url:
        return external_url
    attachment = record.env['ir.attachment'].sudo().search([
        ('res_model', '=', record._name), ('res_field', '=', image_field),
        ('res_id', '=', record.id),
    ], limit=1)
    if not attachment:
        return None
    base_url = record.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
    extension = mimetypes.guess_extension(attachment.mimetype or '') or '.png'
    return '%s/api/v1/apps/image/%s/%s/%s_%s_%s%s' % (
        base_url, attachment.id, image_signature(record.env, attachment),
        image_field, record.id, attachment.checksum[:12], extension)
