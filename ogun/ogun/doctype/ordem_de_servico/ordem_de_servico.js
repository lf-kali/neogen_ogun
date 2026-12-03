// Copyright (c) 2026, NeoGen and contributors
// For license information, please see license.txt

// ogun/ogun/doctype/ordem_de_servico/ordem_de_servico.js

const STATUS_SOLICITAVEIS = ['Pendente', 'Confirmada', 'Adquirindo Peças', 'Cancelada'];

// Técnico "puro": tem o papel Técnico e nenhum superior (mesma regra do server)
function isTecnicoOnly() {
    return (
        frappe.user.has_role('Técnico') &&
        !frappe.user.has_role('Gestor') &&
        !frappe.user.has_role('System Manager')
    );
}

frappe.ui.form.on('Ordem De Servico', {
    onload(frm) {
        frm.set_query('tecnico_responsavel', () => {
            return {
                query: 'ogun.ogun.utils.permissions.tecnico_query',
            };
        });
    },

    refresh(frm) {
        if (!isTecnicoOnly() || frm.is_new()) return;

        // Técnico só finaliza; qualquer outra mudança vira solicitação ao Gestor
        frm.set_df_property('status', 'options', [frm.doc.status, 'Finalizada'].join('\n'));
        frm.set_df_property('tecnico_responsavel', 'read_only', 1);

        frm.add_custom_button('Solicitar mudança de status', () => {
            frappe.prompt(
                [
                    {
                        fieldname: 'status_solicitado',
                        fieldtype: 'Select',
                        label: 'Novo status',
                        options: STATUS_SOLICITAVEIS.join('\n'),
                        reqd: 1,
                    },
                    { fieldname: 'motivo', fieldtype: 'Small Text', label: 'Motivo', reqd: 1 },
                ],
                (values) => {
                    frappe.db
                        .insert({
                            doctype: 'Solicitacao Status OS',
                            ordem_de_servico: frm.doc.name,
                            ...values,
                        })
                        .then((doc) => {
                            frappe.show_alert({
                                message: `Solicitação ${doc.name} enviada ao Gestor.`,
                                indicator: 'green',
                            });
                        });
                },
                'Solicitar mudança de status'
            );
        });
    },

    after_save(frm) {
        // Finalizada, a OS sai do escopo do Técnico (só vê "Em andamento"):
        // volta para a lista em vez de deixar um form que não recarrega mais.
        if (isTecnicoOnly() && frm.doc.status === 'Finalizada') {
            frappe.show_alert({ message: `OS ${frm.doc.name} finalizada.`, indicator: 'green' });
            frappe.set_route('List', 'Ordem De Servico');
        }
    },
});
