# -*- coding: utf-8 -*-
"""Repair homepage noindex, unpublish /home-reware, 301 to /, bust qweb head cache."""
DRY_RUN = False

Page = env["website.page"].sudo().with_context(active_test=False)
if DRY_RUN:
    Page._quote_manage_ui_diagnose_homepage_seo()
    print("DRY_RUN=True: no writes. Set DRY_RUN=False and confirm_apply=APPLY to repair.")
else:
    Page._quote_manage_ui_repair_homepage_seo()
print("Done.")