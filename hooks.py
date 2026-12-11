# -*- coding: utf-8 -*-


def post_init_hook(env):
    """The photo app cannot print without layout templates."""
    env['isd.photobooth.layout.system.type']._ensure_templates()
