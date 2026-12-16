# -*- coding: utf-8 -*-
import re
from collections import OrderedDict, defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_SN_SPLIT_RE = re.compile(r"[\n\r\t,;]+")


class SaleOrderSnAddWizard(models.TransientModel):
    _name = "sale.order.sn.add.wizard"
    _description = "Add order products by serial number"

    order_id = fields.Many2one(
        "sale.order",
        string="Order",
        ondelete="cascade",
    )
    sn_text = fields.Text(
        string="Serial numbers",
        help="Paste one SN per line (Excel column OK), or separate with commas.",
    )
    result_message = fields.Text(string="Result", readonly=True)

    @api.model
    def _parse_sn_tokens(self, raw_text):
        """Return (ordered unique SNs, duplicate SNs that were dropped)."""
        tokens = []
        for part in _SN_SPLIT_RE.split(raw_text or ""):
            sn = (part or "").strip().upper()
            if sn:
                tokens.append(sn)
        seen = set()
        unique = []
        duplicates = []
        for sn in tokens:
            if sn in seen:
                duplicates.append(sn)
                continue
            seen.add(sn)
            unique.append(sn)
        return unique, duplicates

    @api.model
    def _lot_free_qty(self, lot):
        quants = lot.quant_ids.filtered(
            lambda q: q.location_id.usage == "internal"
            or (
                q.location_id.usage == "transit"
                and q.location_id.company_id
            )
        )
        return sum((q.quantity - q.reserved_quantity) for q in quants)

    @api.model
    def _find_lot_for_sn(self, sn, company):
        # Salesmen often lack stock.lot ACL; lookup is read-only resolve → product.
        Lot = self.env["stock.lot"].sudo()
        domain = [("name", "=ilike", sn)]
        if company:
            domain.append(("company_id", "in", [False, company.id]))
        lots = Lot.search(domain)
        if not lots:
            return Lot.browse()
        with_free = lots.filtered(lambda l: self._lot_free_qty(l) > 0)
        if with_free:
            return with_free[0]
        with_on_hand = lots.filtered(lambda l: l.product_qty > 0)
        if with_on_hand:
            return with_on_hand[0]
        return lots[0]

    @api.model
    def _line_name_with_sns(self, base_name, sns):
        base = (base_name or "").strip()
        sn_part = ", ".join(sns)
        marker = "\nSN: "
        if marker in base:
            prefix, _, existing = base.partition(marker)
            old = [s.strip() for s in existing.replace("\n", " ").split(",") if s.strip()]
            merged = list(dict.fromkeys(old + list(sns)))
            return "%s%s%s" % (prefix.rstrip(), marker, ", ".join(merged))
        if not base:
            return "SN: %s" % sn_part
        return "%s%s%s" % (base, marker, sn_part)

    @api.model
    def rw_resolve_sns(self, sn_text, company_id=None):
        """Resolve SN text → product lines (no order write). Used by form dialog."""
        company = (
            self.env["res.company"].browse(company_id)
            if company_id
            else self.env.company
        )
        sns, duplicates = self._parse_sn_tokens(sn_text)
        if not sns:
            return {
                "lines": [],
                "skipped": [],
                "duplicates": [],
                "error": _(
                    "Enter at least one serial number (one per line, or comma-separated)."
                ),
            }

        skipped = []
        by_product = defaultdict(OrderedDict)
        for sn in sns:
            lot = self._find_lot_for_sn(sn, company)
            if not lot:
                skipped.append("%s: not found" % sn)
                continue
            free = self._lot_free_qty(lot)
            if free <= 0:
                if lot.product_qty > 0:
                    skipped.append("%s: no free stock (reserved)" % sn)
                else:
                    skipped.append("%s: no stock" % sn)
                continue
            product = lot.product_id
            if not product:
                skipped.append("%s: lot has no product" % sn)
                continue
            by_product[product.id][sn] = True

        lines = []
        for product_id, sn_map in by_product.items():
            sn_list = list(sn_map.keys())
            product = self.env["product.product"].browse(product_id)
            lines.append(
                {
                    "product_id": product.id,
                    "product_uom_qty": float(len(sn_list)),
                    "display_name": product.display_name,
                    "sns": sn_list,
                }
            )
        return {
            "lines": lines,
            "skipped": skipped,
            "duplicates": list(dict.fromkeys(duplicates)),
            "error": False,
        }

    def action_add_products(self):
        """Server fallback: write lines on a saved order (prefer form dialog)."""
        self.ensure_one()
        order = self.order_id
        if not order:
            raise UserError(_("Missing sale order."))
        if order.state not in ("draft", "sent"):
            raise UserError(
                _("Products can only be added on quotations (draft or sent).")
            )
        result = self.rw_resolve_sns(
            self.sn_text,
            company_id=order.company_id.id if order.company_id else None,
        )
        if result.get("error"):
            raise UserError(result["error"])

        skipped = result["skipped"]
        duplicates = result["duplicates"]
        lines_data = result["lines"]
        if not lines_data:
            msg_lines = [_("No products added.")]
            if duplicates:
                msg_lines.append(
                    _("Duplicates ignored: %s") % ", ".join(duplicates)
                )
            if skipped:
                msg_lines.append(_("Skipped:"))
                msg_lines.extend("  - %s" % s for s in skipped)
            self.result_message = "\n".join(msg_lines)
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("No products added"),
                    "message": self.result_message,
                    "type": "warning",
                    "sticky": True,
                    "next": {
                        "type": "ir.actions.act_window",
                        "res_model": self._name,
                        "res_id": self.id,
                        "views": [(False, "form")],
                        "target": "new",
                    },
                },
            }

        Sol = self.env["sale.order.line"]
        added_units = 0
        for row in lines_data:
            sn_list = row["sns"]
            qty = row["product_uom_qty"]
            product_id = row["product_id"]
            product = self.env["product.product"].browse(product_id)
            existing = order.order_line.filtered(
                lambda l, pid=product_id: not l.display_type
                and not l.is_delivery
                and l.product_id.id == pid
            )[:1]
            if existing:
                line = existing
                new_qty = line.product_uom_qty + qty
                new_name = self._line_name_with_sns(line.name, sn_list)
                line.write({"product_uom_qty": new_qty, "name": new_name})
            else:
                line = Sol.create(
                    {
                        "order_id": order.id,
                        "product_id": product.id,
                        "product_uom_qty": qty,
                    }
                )
                line.write(
                    {"name": self._line_name_with_sns(line.name, sn_list)}
                )
            added_units += len(sn_list)

        msg_lines = [
            _("Added %(units)s unit(s) across %(skus)s product(s).")
            % {"units": added_units, "skus": len(lines_data)}
        ]
        if duplicates:
            msg_lines.append(_("Duplicates ignored: %s") % ", ".join(duplicates))
        if skipped:
            msg_lines.append(_("Skipped:"))
            msg_lines.extend("  - %s" % s for s in skipped)
        self.result_message = "\n".join(msg_lines)

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Products added by SN"),
                "message": self.result_message,
                "type": "success" if not skipped else "warning",
                "sticky": bool(skipped),
                "next": {"type": "ir.actions.act_window_close"},
            },
        }
