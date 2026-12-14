# -*- coding: utf-8 -*-
"""Apply Perth laptop CTR meta (titles/descriptions only — no UI).

Prod: GitHub Actions → Run Odoo shell → script: apply_seo_laptop_ctr_shell.py
Shop root <title> also needs the website_sale controller deploy.
"""
Page = env["website.page"].sudo()
if hasattr(Page, "_quote_manage_ui_apply_seo_metadata"):
    Page._quote_manage_ui_apply_seo_metadata()
    print("Applied page + category SEO metadata.")
else:
    print("ERROR: _quote_manage_ui_apply_seo_metadata missing — deploy module first.")

# Echo key targets for log verification
for url in (
    "/second-hand-laptops-perth",
    "/refurbished-computers-perth",
):
    page = Page.search([("url", "=", url)], limit=1)
    if page:
        print(f"{url} title: {page.website_meta_title!r}")
        print(f"{url} desc: {(page.website_meta_description or '')[:120]!r}...")

cats = env["product.public.category"].sudo().search(
    [("parent_id", "=", False), ("name", "=", "Laptops")], limit=1
)
if cats:
    print(f"Laptops cat title: {cats.website_meta_title!r}")
