// Copyright (c) 2026, NeoGen and contributors
// For license information, please see license.txt

frappe.ui.form.on('Solicitacao Status OS', {
    refresh(frm) {
        const gestor = frappe.user.has_role('Gestor') || frappe.user.has_role('System Manager');
        if (frm.is_new() || !gestor || frm.doc.situacao !== 'Pendente') return;

        frm.add_custom_button('Aprovar', () => {
            frappe.confirm(
                `Aplicar o status "${frm.doc.status_solicitado}" na OS ${frm.doc.ordem_de_servico}?`,
                () => frm.call('aprovar').then(() => frm.reload_doc())
            );
        }, 'Análise');

        frm.add_custom_button('Rejeitar', () => {
            frappe.prompt(
                { fieldname: 'resposta', fieldtype: 'Small Text', label: 'Motivo da rejeição', reqd: 1 },
                ({ resposta }) => frm.call('rejeitar', { resposta }).then(() => frm.reload_doc()),
                'Rejeitar solicitação'
            );
        }, 'Análise');
    },
});
