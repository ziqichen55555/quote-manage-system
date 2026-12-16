/** @odoo-module **/

import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { Component, useState } from "@odoo/owl";

function lineNameWithSns(baseName, sns) {
    const base = (baseName || "").trim();
    const snPart = sns.join(", ");
    const marker = "\nSN: ";
    if (base.includes(marker)) {
        const idx = base.indexOf(marker);
        const prefix = base.slice(0, idx).replace(/\s+$/, "");
        const existing = base
            .slice(idx + marker.length)
            .replace(/\n/g, " ")
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean);
        const merged = [...new Set([...existing, ...sns])];
        return `${prefix}${marker}${merged.join(", ")}`;
    }
    if (!base) {
        return `SN: ${snPart}`;
    }
    return `${base}${marker}${snPart}`;
}

export class SnAddDialog extends Component {
    static template = "quote_manage_ui.SnAddDialog";
    static components = { Dialog };
    static props = {
        close: Function,
        record: Object,
    };

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.state = useState({
            snText: "",
            busy: false,
            resultMessage: "",
        });
    }

    _companyId() {
        const company = this.props.record.data.company_id;
        if (Array.isArray(company)) {
            return company[0] || false;
        }
        return company || false;
    }

    _isProductLine(rec) {
        const data = rec.data;
        if (data.display_type) {
            return false;
        }
        if (data.is_delivery) {
            return false;
        }
        return Boolean(data.product_id);
    }

    _productId(rec) {
        const pid = rec.data.product_id;
        return Array.isArray(pid) ? pid[0] : pid;
    }

    async onAdd() {
        if (this.state.busy) {
            return;
        }
        this.state.busy = true;
        this.state.resultMessage = "";
        try {
            const result = await this.orm.call(
                "sale.order.sn.add.wizard",
                "rw_resolve_sns",
                [this.state.snText, this._companyId()]
            );
            if (result.error) {
                this.state.resultMessage = result.error;
                return;
            }
            const lines = result.lines || [];
            if (!lines.length) {
                const parts = [_t("No products added.")];
                if (result.duplicates?.length) {
                    parts.push(
                        _t("Duplicates ignored: %s", result.duplicates.join(", "))
                    );
                }
                if (result.skipped?.length) {
                    parts.push(_t("Skipped:"));
                    for (const s of result.skipped) {
                        parts.push(`  - ${s}`);
                    }
                }
                this.state.resultMessage = parts.join("\n");
                return;
            }

            const list = this.props.record.data.order_line;
            let addedUnits = 0;
            for (const row of lines) {
                const sns = row.sns || [];
                const qty = row.product_uom_qty || sns.length || 1;
                const existing = list.records.find(
                    (r) =>
                        this._isProductLine(r) &&
                        this._productId(r) === row.product_id
                );
                if (existing) {
                    const newQty = (existing.data.product_uom_qty || 0) + qty;
                    const newName = lineNameWithSns(existing.data.name, sns);
                    await existing.update({
                        product_uom_qty: newQty,
                        name: newName,
                    });
                } else {
                    const newRec = await list.addNewRecord({
                        context: {
                            default_product_id: row.product_id,
                            default_product_uom_qty: qty,
                        },
                        mode: "readonly",
                    });
                    const newName = lineNameWithSns(newRec.data.name, sns);
                    await newRec.update({ name: newName });
                }
                addedUnits += sns.length || qty;
            }

            const msgParts = [
                _t(
                    "Added %s unit(s) across %s product(s). Save the quotation when ready.",
                    addedUnits,
                    lines.length
                ),
            ];
            if (result.duplicates?.length) {
                msgParts.push(
                    _t("Duplicates ignored: %s", result.duplicates.join(", "))
                );
            }
            if (result.skipped?.length) {
                msgParts.push(_t("Skipped: %s", result.skipped.join("; ")));
            }
            this.notification.add(msgParts.join("\n"), {
                title: _t("Products added by SN"),
                type: result.skipped?.length ? "warning" : "success",
            });
            this.props.close();
        } finally {
            this.state.busy = false;
        }
    }
}
