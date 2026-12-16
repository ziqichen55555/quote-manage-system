/** @odoo-module **/

import { FormController } from "@web/views/form/form_controller";
import { patch } from "@web/core/utils/patch";
import { SnAddDialog } from "./sn_add_dialog";

patch(FormController.prototype, {
    /**
     * Open Add-by-SN dialog without saving the form first, so a new quotation
     * is not created until the user explicitly saves.
     */
    async beforeExecuteActionButton(clickParams) {
        if (
            this.props.resModel === "sale.order" &&
            clickParams.name === "action_open_sn_add_wizard"
        ) {
            const state = this.model.root.data.state;
            if (state && !["draft", "sent"].includes(state)) {
                return false;
            }
            this.dialogService.add(SnAddDialog, {
                record: this.model.root,
            });
            return false;
        }
        return super.beforeExecuteActionButton(...arguments);
    },
});
