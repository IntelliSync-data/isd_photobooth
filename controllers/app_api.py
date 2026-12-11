# -*- coding: utf-8 -*-
"""The API of the photo app (WPF), same addresses and answers as PJ_PhotoApp.

The app only needs its base URL changed to talk to Odoo instead. It reads the
JSON strictly: field names, number against text, and no null where it expects
a number all matter. Compare with PJ_PhotoApp before changing an answer.
"""

import functools
import json
import logging

import psycopg2

from odoo import http
from odoo.http import request, Response, content_disposition
from odoo.tools import consteq

from ..models.isd_photobooth_app_mixin import image_signature
from ..tools.app_error import AppError

_logger = logging.getLogger(__name__)

PAYMENT_PROVIDERS = ('free', 'cash', 'topup', 'transfer', 'fix', 'promotion')
PING_FLAGS = ('connection', 'printer', 'camera', 'bill_acceptor')
# Promotions start and end at midnight here; the app has no user, so no timezone
APP_TIMEZONE = 'Asia/Ho_Chi_Minh'


def app_json(data, status=200):
    return Response(
        json.dumps(data, ensure_ascii=False), status=status,
        content_type='application/json; charset=utf-8')


def app_route(path, methods, booth=True):
    """A route of the photo app. With booth, the method gets the booth of the
    token, which must be the one of the address when that has one."""
    def decorator(method):
        @http.route(path, type='http', auth='public', methods=methods,
                    csrf=False, save_session=False)
        @functools.wraps(method)
        def wrapper(self, photo_app_id=None, **kwargs):
            request.update_context(photobooth_app=True, tz=APP_TIMEZONE)
            Booth = request.env['isd.photobooth'].sudo()
            try:
                # An error must leave nothing half written behind
                with request.env.cr.savepoint():
                    if not booth:
                        return app_json(method(self, Booth, **kwargs))
                    record = Booth._app_authenticate(
                        request.httprequest.headers.get('Authorization', '').strip())
                    if photo_app_id is not None and record.id != photo_app_id:
                        raise AppError('Wrong token!', 'permission_error', 403)
                    return app_json(method(self, record, **kwargs))
            except AppError as error:
                return app_json({
                    'message': error.message,
                    'error_code': error.error_code,
                    'detail': error.message,
                }, status=error.status)
            except psycopg2.OperationalError:
                # Odoo runs the request again
                raise
            except Exception:
                _logger.exception('Photo app API: %s failed', request.httprequest.path)
                return app_json({
                    'message': 'Internal server error',
                    'error_code': 'internal_error',
                    'detail': 'Internal server error',
                }, status=500)
        return wrapper
    return decorator


def _invalid(name):
    return AppError(f'Invalid value: {name}', 'validation_error', 422)


def _body():
    try:
        data = json.loads(request.httprequest.get_data(as_text=True) or '{}')
    except ValueError:
        raise _invalid('body')
    if not isinstance(data, dict):
        raise _invalid('body')
    return data


def _integer(data, name, default=None):
    value = data.get(name, default)
    # bool is an int in Python; 2.5 prints make no sense
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != int(value):
        raise _invalid(name)
    if abs(value) > 2147483647:
        raise _invalid(name)
    return int(value)


def _provider(data):
    provider = data.get('payment_provider', 'cash')
    if provider not in PAYMENT_PROVIDERS:
        raise _invalid('payment_provider')
    return provider


def _promo(data):
    code = data.get('promo_code')
    if code is not None and not isinstance(code, str):
        raise _invalid('promo_code')
    return (code or '').strip()


class PhotoAppApi(http.Controller):

    # ------------------------------------------------------------------
    # Installation and configuration
    # ------------------------------------------------------------------

    @app_route('/api/v1/apps/setup_photoapp', ['POST'], booth=False)
    def setup_photoapp(self, Booth, **kwargs):
        code = _body().get('code')
        if not isinstance(code, str):
            raise _invalid('code')
        booth, token = Booth._app_install(code.strip())
        return {**booth._app_info(), 'access_token': token}

    @app_route('/api/v1/apps/check_version', ['GET'], booth=False)
    def check_version(self, Booth, version='', **kwargs):
        update = Booth.env['isd.photobooth.app.version']._get_update(version)
        return {
            'action': 'update' if update else None,
            'package_url': update.package_url or None,
            'version': update.version or None,
            'message': 'Update available' if update else 'No update available',
        }

    @app_route('/api/v1/apps/<int:photo_app_id>/info', ['GET'])
    def info(self, booth, **kwargs):
        return booth._app_info()

    @app_route('/api/v1/apps/<int:photo_app_id>/layouts', ['GET'])
    def layouts(self, booth, **kwargs):
        return booth._app_layouts()

    @app_route('/api/v1/apps/layouts_system', ['GET'])
    def layouts_system(self, booth, **kwargs):
        return booth._app_print_configs()

    # ------------------------------------------------------------------
    # Hardware
    # ------------------------------------------------------------------

    @app_route('/api/v1/apps/<int:photo_app_id>/ping', ['POST'])
    def ping(self, booth, **kwargs):
        body = _body()
        data = {}
        for name in PING_FLAGS:
            if name in body:
                if not isinstance(body[name], bool):
                    raise _invalid(name)
                data[name] = body[name]
        if 'printer_paper_count' in body:
            data['printer_paper_count'] = _integer(body, 'printer_paper_count')
        booth._app_ping(data)
        return {'message': 'pong'}

    @app_route('/api/v1/apps_status/<int:photo_app_id>/reset_printer', ['POST'])
    def reset_printer(self, booth, **kwargs):
        booth.action_reset_printer()
        return {'message': 'Printer reset successfully.'}

    # ------------------------------------------------------------------
    # Payments
    # ------------------------------------------------------------------

    @app_route('/api/v1/apps/<int:photo_app_id>/check_promo_code', ['GET'])
    def check_promo_code(self, booth, code='', **kwargs):
        promotion = booth._app_promo_code(code.strip()).promotion_id
        return {
            'type': promotion.type,
            'amount_off': promotion.amount_off,
            'percent_off': promotion.percent_off,
        }

    @app_route('/api/v1/apps/<int:photo_app_id>/payments/calc', ['POST'])
    def calc_payment(self, booth, **kwargs):
        data = _body()
        cost = booth._app_price(
            booth._app_layout(_integer(data, 'layout_id')), _integer(data, 'quantity'))
        if _promo(data):
            cost -= booth._app_promo_code(_promo(data)).promotion_id.get_price_off(cost)
        return {'cost': cost}

    @app_route('/api/v1/apps/<int:photo_app_id>/payments/create', ['POST'])
    def create_payment(self, booth, **kwargs):
        data = _body()
        quantity = _integer(data, 'quantity')
        if quantity <= 0:
            raise _invalid('quantity')
        transaction = booth._app_create_payment(
            _integer(data, 'layout_id'), quantity, _provider(data), _promo(data))
        return {'payment_id': transaction.id}

    @app_route('/api/v1/apps/<int:photo_app_id>/payments/pre_confirm', ['POST'])
    def pre_confirm_payment(self, booth, **kwargs):
        data = _body()
        booth._app_pre_confirm(_integer(data, 'payment_id'), _promo(data))
        return {'status': 'success'}

    @app_route('/api/v1/apps/<int:photo_app_id>/payments/confirm', ['POST'])
    def confirm_payment(self, booth, **kwargs):
        data = _body()
        amount = data.get('real_price') or 0
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise _invalid('real_price')
        transaction = booth._app_transaction(_integer(data, 'payment_id'), lock=True)
        transaction.confirm_payment(_provider(data), amount)
        return {'status': transaction.status}

    @app_route('/api/v1/apps/<int:photo_app_id>/payments/<int:payment_id>/media_upload',
               ['POST'])
    def media_upload(self, booth, payment_id, **kwargs):
        files = request.httprequest.files
        transaction = booth._app_transaction(payment_id)
        transaction._upload_medias(files.getlist('images') + files.getlist('video'))
        return {'web_medias_url': transaction._get_download_url()}

    # ------------------------------------------------------------------
    # Files
    # ------------------------------------------------------------------

    @http.route('/api/v1/apps/image/<int:attachment_id>/<string:signature>/<string:filename>',
                type='http', auth='public', methods=['GET'], save_session=False)
    def image(self, attachment_id, signature, filename):
        """A picture kept in Odoo; the signature is in the config and layouts."""
        attachment = request.env['ir.attachment'].sudo().browse(attachment_id).exists()
        if (not attachment or not (attachment.res_model or '').startswith('isd.photobooth')
                or not consteq(signature, image_signature(request.env, attachment))):
            raise request.not_found()
        return request.env['ir.binary'].sudo()._get_stream_from(attachment).get_response()

    @http.route('/isd_photobooth/layout_templates/export', type='http', auth='user',
                methods=['GET'])
    def export_layout_templates(self, ids=''):
        """The templates as a file isd_layout_builder and PJ_PhotoApp also read."""
        Template = request.env['isd.photobooth.layout.system.type']
        wanted = [int(i) for i in ids.split(',') if i.isdigit()]
        templates = Template.search(
            [('id', 'in', wanted)] if wanted else [('photobooth_id', '=', False)])
        data = templates._export_dicts()
        return request.make_response(
            json.dumps({'success': True, 'total': len(data), 'data': data},
                       ensure_ascii=False, indent=2),
            headers=[
                ('Content-Type', 'application/json; charset=utf-8'),
                ('Content-Disposition', content_disposition('layout_templates.json')),
            ])
