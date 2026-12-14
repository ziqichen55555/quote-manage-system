# -*- coding: utf-8 -*-
"""1.0.232 — CTR-focused Perth laptop meta (GSC: refurbished laptop perth)."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    Page = env["website.page"]
    if hasattr(Page, "_quote_manage_ui_apply_seo_metadata"):
        Page._quote_manage_ui_apply_seo_metadata()
