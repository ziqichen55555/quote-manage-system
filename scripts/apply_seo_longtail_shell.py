# -*- coding: utf-8 -*-
"""Apply Perth/long-tail SEO metadata + legacy home redirects on production."""
DRY_RUN = False

Page = env["website.page"].sudo().with_context(active_test=False)
if DRY_RUN:
    Page._quote_manage_ui_diagnose_homepage_seo()
    print("DRY_RUN=True: no writes.")
else:
    Page._quote_manage_ui_repair_homepage_seo()
    print("Long-tail SEO apply done.")
print("Done.")
