# -*- coding: utf-8 -*-
"""1.0.234 — Sync Add by SN button onto sale.order form (arch may be noupdate-locked)."""


def migrate(cr, version):
    cr.execute(
        """
        SELECT res_id FROM ir_model_data
        WHERE module = 'quote_manage_ui' AND name = 'view_order_form_inherit_ui'
        """
    )
    row = cr.fetchone()
    if not row:
        return
    view_id = row[0]
    arch = """
<data>
    <xpath expr="//sheet" position="attributes">
        <attribute name="class">o_form_sheet shadow-sm rounded-3</attribute>
    </xpath>
    <xpath expr="//div[hasclass('oe_title')]" position="attributes">
        <attribute name="class">oe_title mb-4</attribute>
    </xpath>
    <xpath expr="//group[@name='sale_header']" position="attributes">
        <attribute name="class">sale_header g-4</attribute>
    </xpath>
    <xpath expr="//div[@name='button_box']" position="attributes">
        <attribute name="class">oe_button_box mb-3</attribute>
    </xpath>
    <xpath expr="//header" position="inside">
        <button name="action_open_sn_add_wizard"
                string="Add by SN"
                type="object"
                class="btn-secondary"
                invisible="state not in ('draft', 'sent')"/>
    </xpath>
</data>
"""
    cr.execute(
        "UPDATE ir_ui_view SET arch_db = jsonb_build_object('en_US', %s) WHERE id = %s",
        (arch, view_id),
    )
