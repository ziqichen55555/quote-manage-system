# -*- coding: utf-8 -*-
"""1.0.230 — Repair homepage indexability, redirect /home-reware, bust head t-cache."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["website.page"]._quote_manage_ui_repair_homepage_seo()
    env["ir.attachment"].sudo().search([
        ("url", "like", "/web/assets/%"),
        ("name", "like", "web.assets_frontend%"),
    ]).unlink()