# -*- coding: utf-8 -*-
"""DRY_RUN: why Add by SN might not show in UI despite arch containing it."""
print("=" * 72)
print("Probe Add by SN visibility")
print("=" * 72)

# Raw inherit arch button attrs
data = env["ir.model.data"].search(
    [("module", "=", "quote_manage_ui"), ("name", "=", "view_order_form_inherit_ui")],
    limit=1,
)
view = env["ir.ui.view"].browse(data.res_id)
arch = view.arch_db or ""
idx = arch.find("Add by SN")
print("--- inherit button context ---")
print(arch[max(0, idx - 250) : idx + 200])

# All sale.order form inherits mentioning header / SN
forms = env["ir.ui.view"].search(
    [("model", "=", "sale.order"), ("type", "=", "form"), ("active", "=", True)]
)
print("\nactive sale.order form views: %s" % len(forms))
for v in forms.sorted(key=lambda r: (r.priority, r.id)):
    a = v.arch_db or ""
    hit = "Add by SN" in a or "action_open_sn_add_wizard" in a
    print(
        "  id=%s prio=%s name=%r inherit_id=%s hit_sn=%s"
        % (v.id, v.priority, v.name, v.inherit_id.id if v.inherit_id else None, hit)
    )

# Combined arch for base form
base = env.ref("sale.view_order_form")
print("\nbase form id=%s" % base.id)
combined = base.get_combined_arch()
print("combined has Add by SN: %s" % ("Add by SN" in combined))
print("combined has action_open_sn_add_wizard: %s" % ("action_open_sn_add_wizard" in combined))
if "Add by SN" in combined:
    cidx = combined.find("Add by SN")
    print("--- combined button context ---")
    print(combined[max(0, cidx - 350) : cidx + 250])
else:
    # Search nearby header buttons to see what won
    for needle in ("action_quotation_send", "action_confirm", "Confirm", "header"):
        if needle in combined:
            print("combined contains %r" % needle)

# Groups on button via xpath in inherit
import re
from lxml import etree

root = etree.fromstring(arch.encode("utf-8") if isinstance(arch, str) else arch)
for btn in root.xpath("//button"):
    s = btn.get("string") or ""
    if "SN" in s or "sn" in (btn.get("name") or ""):
        print("\nbutton attrs: %s" % {k: btn.get(k) for k in btn.attrib})

# Sample draft SO — fields_view_get as admin
Order = env["sale.order"]
draft = Order.search([("state", "=", "draft")], limit=1)
print("\nsample draft SO: %s" % (draft.display_name if draft else None))
# fields_view_get like UI
fvg = Order.get_view(view_id=base.id, view_type="form")
arch_ui = fvg.get("arch") or ""
print("get_view arch has Add by SN: %s" % ("Add by SN" in arch_ui))
if "Add by SN" in arch_ui:
    uidx = arch_ui.find("Add by SN")
    print("--- get_view button context ---")
    print(arch_ui[max(0, uidx - 350) : uidx + 250])

print("\nDone.")
