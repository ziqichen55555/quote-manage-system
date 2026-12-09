# -*- coding: utf-8 -*-
"""Read-only: why SN PC1FVNG2 blocks validate on S00203 after S00202 cancel/return."""
SERIALS = ["PC1FVNG2"]
ORDERS = ["S00202", "S00203", "202", "203"]

Lot = env["stock.lot"].sudo()
Quant = env["stock.quant"].sudo()
MoveLine = env["stock.move.line"].sudo()
Picking = env["stock.picking"].sudo()
SO = env["sale.order"].sudo()
Product = env["product.product"].sudo()

print("=== ORDERS ===")
for name in ORDERS:
    sos = SO.search([("name", "ilike", name)], order="id desc", limit=5)
    if not sos:
        print(f"  no SO matching {name!r}")
        continue
    for so in sos:
        print(
            f"\nSO {so.name} id={so.id} state={so.state} "
            f"invoice_status={so.invoice_status} partner={so.partner_id.name!r}"
        )
        for line in so.order_line.filtered(lambda l: l.product_id.type == "product"):
            print(
                f"  line {line.product_id.default_code!r} "
                f"qty={line.product_uom_qty:g} delivered={line.qty_delivered:g} "
                f"name={line.product_id.display_name[:80]!r}"
            )
        picks = so.picking_ids.sorted("id")
        print(f"  pickings: {len(picks)}")
        for p in picks:
            print(
                f"    {p.name} state={p.state:10} "
                f"{p.location_id.complete_name} -> {p.location_dest_id.complete_name} "
                f"origin={p.origin!r} return={bool(getattr(p, 'return_id', False) and p.return_id)}"
            )
            for ml in p.move_line_ids:
                lot_name = ml.lot_id.name if ml.lot_id else (ml.lot_name or "")
                qty = ml.quantity if "quantity" in ml._fields else getattr(ml, "qty_done", 0)
                print(
                    f"      ml product={ml.product_id.default_code!r} "
                    f"lot={lot_name!r} qty={qty:g} state={ml.state} "
                    f"{ml.location_id.complete_name}->{ml.location_dest_id.complete_name}"
                )

print("\n=== SERIALS / LOTS ===")
for sn in SERIALS:
    lots = Lot.search([("name", "=", sn)])
    if not lots:
        lots = Lot.search([("name", "ilike", sn)])
    print(f"\nSN={sn!r} lot_count={len(lots)}")
    for lot in lots:
        prod = lot.product_id
        print(
            f"  lot_id={lot.id} product_id={prod.id} "
            f"sku={prod.default_code!r} name={prod.display_name[:90]!r} "
            f"tracking={prod.tracking} active={prod.active}"
        )
        quants = Quant.search([("lot_id", "=", lot.id)])
        total_abs = 0.0
        print(f"  quants: {len(quants)}")
        for q in quants.sorted(lambda x: x.location_id.complete_name):
            total_abs += abs(q.quantity or 0.0)
            print(
                f"    loc={q.location_id.complete_name!r} usage={q.location_id.usage} "
                f"qty={q.quantity:g} reserved={q.reserved_quantity:g} "
                f"product={q.product_id.default_code!r} quant_id={q.id}"
            )
        # Same check Odoo uses in stock.quant.check_quantity
        groups = {}
        for q in quants.filtered(lambda x: x.location_id.usage != "inventory" and x.lot_id):
            key = (q.product_id.id, q.location_id.id, q.lot_id.id)
            groups[key] = groups.get(key, 0.0) + (q.quantity or 0.0)
        print("  check_quantity groups (abs>1 => validate error):")
        for (pid, lid, lotid), qty in groups.items():
            loc = env["stock.location"].browse(lid)
            prod2 = Product.browse(pid)
            flag = " *** WOULD FAIL ***" if abs(qty) > 1 else ""
            print(
                f"    product={prod2.default_code!r} loc={loc.complete_name!r} "
                f"sum_qty={qty:g}{flag}"
            )
        # Also any other lots with same name different product
        same_name = Lot.search([("name", "=", lot.name)])
        if len(same_name) > 1:
            print(f"  DUPLICATE lot name across products: {len(same_name)}")
            for sl in same_name:
                print(f"    lot={sl.id} sku={sl.product_id.default_code!r}")

        mls = MoveLine.search([("lot_id", "=", lot.id)], order="date asc, id asc")
        print(f"  move_lines: {len(mls)}")
        for ml in mls:
            qty = ml.quantity if "quantity" in ml._fields else getattr(ml, "qty_done", 0)
            sale = ""
            if ml.picking_id and ml.picking_id.sale_id:
                sale = ml.picking_id.sale_id.name
            print(
                f"    {ml.date} state={ml.state:10} "
                f"{ml.location_id.complete_name}->{ml.location_dest_id.complete_name} "
                f"qty={qty:g} pick={ml.picking_id.name if ml.picking_id else '-'} "
                f"sale={sale!r} product={ml.product_id.default_code!r}"
            )

# Cross-check: same SKU stocked under other serials? and S00203 reserved lots
print("\n=== S00203 RESERVATION DETAIL ===")
so203 = SO.search([("name", "=", "S00203")], limit=1)
if not so203:
    so203 = SO.search([("name", "ilike", "203")], order="id desc", limit=1)
if so203:
    print(f"Using {so203.name}")
    for p in so203.picking_ids:
        print(f" picking {p.name} state={p.state}")
        for m in p.move_ids:
            print(
                f"  move {m.product_id.default_code!r} demand={m.product_uom_qty:g} "
                f"state={m.state} reserved={getattr(m, 'quantity', 0):g}"
            )
            for ml in m.move_line_ids:
                print(
                    f"    reserved lot={(ml.lot_id.name if ml.lot_id else ml.lot_name)!r} "
                    f"qty={ml.quantity:g} "
                    f"{ml.location_id.complete_name}->{ml.location_dest_id.complete_name}"
                )
else:
    print("S00203 not found")

print("\nDone.")
