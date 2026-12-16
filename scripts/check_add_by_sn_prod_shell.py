# -*- coding: utf-8 -*-
"""DRY_RUN probe: is Add by SN on production sale.order form + files on disk?"""
import os

print("=" * 72)
print("Probe Add by SN on production")
print("=" * 72)

mod = env["ir.module.module"].search([("name", "=", "quote_manage_ui")], limit=1)
print("module state=%s latest_version=%s" % (mod.state, mod.latest_version))

# Files on disk in container
paths = [
    "/mnt/custom-addons/quote_manage_ui/views/sale_order_views.xml",
    "/mnt/custom-addons/quote_manage_ui/views/sale_order_sn_add_wizard_views.xml",
    "/mnt/custom-addons/quote_manage_ui/static/src/js/sn_add_form_patch.js",
    "/mnt/custom-addons/quote_manage_ui/wizard/sale_order_sn_add_wizard.py",
    "/mnt/custom-addons/quote_manage_ui/__manifest__.py",
]
for p in paths:
    exists = os.path.isfile(p)
    print("file %s exists=%s" % (p, exists))
    if exists and p.endswith("sale_order_views.xml"):
        with open(p, "r", encoding="utf-8") as f:
            body = f.read()
        print("  xml has Add by SN: %s" % ("Add by SN" in body))
        print("  xml has action_open_sn_add_wizard: %s" % ("action_open_sn_add_wizard" in body))
    if exists and p.endswith("__manifest__.py"):
        with open(p, "r", encoding="utf-8") as f:
            body = f.read()
        for line in body.splitlines():
            if "version" in line and "1.0" in line:
                print("  " + line.strip())
                break
            if "sn_add" in line:
                print("  " + line.strip())

# DB view
data = env["ir.model.data"].search(
    [("module", "=", "quote_manage_ui"), ("name", "=", "view_order_form_inherit_ui")],
    limit=1,
)
print("xmlid view_order_form_inherit_ui res_id=%s noupdate=%s" % (data.res_id, data.noupdate))
view = env["ir.ui.view"].browse(data.res_id) if data else env["ir.ui.view"]
if view:
    arch = view.arch_db or ""
    print("view id=%s name=%r active=%s" % (view.id, view.name, view.active))
    print("arch has Add by SN: %s" % ("Add by SN" in arch))
    print("arch has action_open_sn_add_wizard: %s" % ("action_open_sn_add_wizard" in arch))
    print("arch snippet:\n%s" % arch[:800])

# wizard model
print("model sale.order.sn.add.wizard exists: %s" % ("sale.order.sn.add.wizard" in env))
wiz_view = env["ir.ui.view"].search(
    [("model", "=", "sale.order.sn.add.wizard")], limit=5
)
print("wizard views: %s" % [(v.id, v.name) for v in wiz_view])

# method on sale.order
print("has action_open_sn_add_wizard: %s" % hasattr(env["sale.order"], "action_open_sn_add_wizard"))

print("\nDone.")
