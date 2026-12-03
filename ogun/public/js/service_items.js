// Comportamento de front compartilhado entre Orçamento e Ordem de Serviço.
// Carregado via app_include_js (hooks.py), uma única vez, para não duplicar
// handlers de 'Item Fluxo' e 'Acessorio Cliente' nos JS de cada DocType.

// ─── Itens (Item Fluxo): rate pela Price List, amount e total ───────────────
function ogunRecalcRow(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    frappe.model.set_value(cdt, cdn, 'amount', flt(row.qty) * flt(row.rate));
}

function ogunRecalcTotal(frm) {
    const total = (frm.doc.itens || []).reduce((sum, r) => sum + flt(r.qty) * flt(r.rate), 0);
    frm.set_value('total', total);
}

frappe.ui.form.on('Item Fluxo', {
    async item_code(frm, cdt, cdn) {
        const row = locals[cdt][cdn];
        if (!row.item_code) return;

        // Espelha ItemPriceResolver (server): só preenche se o rate estiver vazio
        if (!flt(row.rate)) {
            const { message } = await frappe.call({
                method: 'ogun.ogun.utils.pricing.get_item_rate',
                args: { item_code: row.item_code },
            });
            await frappe.model.set_value(cdt, cdn, 'rate', flt(message));
        }
        ogunRecalcRow(frm, cdt, cdn);
    },
    qty(frm, cdt, cdn) {
        ogunRecalcRow(frm, cdt, cdn);
    },
    rate(frm, cdt, cdn) {
        ogunRecalcRow(frm, cdt, cdn);
    },
    amount(frm) {
        ogunRecalcTotal(frm);
    },
    itens_remove(frm) {
        ogunRecalcTotal(frm);
    },
});

// ─── Acessórios: flags do Tipo Acessorio aplicadas na hora ──────────────────
const OGUN_FLAGS = [
    'tem_padrao_tomada',
    'tem_tipo_conector',
    'tem_potencia_watts',
    'tem_capacidade',
    'tem_classe_velocidade',
    'tem_conectividade_sem_fio',
    'tem_layout',
];

frappe.ui.form.on('Acessorio Cliente', {
    async tipo_acessorio(frm, cdt, cdn) {
        const row = locals[cdt][cdn];
        if (!row.tipo_acessorio) return;

        const { message } = await frappe.db.get_value('Tipo Acessorio', row.tipo_acessorio, OGUN_FLAGS);
        for (const flag of OGUN_FLAGS) {
            await frappe.model.set_value(cdt, cdn, `_${flag}`, message ? message[flag] || 0 : 0);
        }
        frm.refresh_field('acessorios_entregues');
    },
});
