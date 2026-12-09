# -*- coding: utf-8 -*-
"""1.0.231 — Long-tail Perth SEO pages, meta refresh, legacy /-1 redirect."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    ICP = env["ir.config_parameter"].sudo()
    Page = env["website.page"]

    # Push landing-page QWeb from XML (second-hand laptops + refurbished copy).
    ICP.set_param("quote_manage_ui.sync_inline_page_arch_from_xml", "true")
    try:
        if hasattr(Page, "_quote_manage_ui_sync_inline_page_archs_from_module_xml"):
            Page._quote_manage_ui_sync_inline_page_archs_from_module_xml()
    finally:
        ICP.set_param("quote_manage_ui.sync_inline_page_arch_from_xml", "false")

    if hasattr(Page, "_quote_manage_ui_repair_homepage_seo"):
        Page._quote_manage_ui_repair_homepage_seo()
    elif hasattr(Page, "_quote_manage_ui_apply_seo_metadata"):
        Page._quote_manage_ui_apply_seo_metadata()

    env["ir.attachment"].sudo().search([
        ("url", "like", "/web/assets/%"),
        ("name", "like", "web.assets_frontend%"),
    ]).unlink()
