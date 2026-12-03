// ogun/ogun/doctype/orcamento/orcamento.js

frappe.ui.form.on('Orcamento', {
    refresh(frm) {
        // Só mostra o botão se o orçamento já estiver salvo (tem um "name")
        // e status permitir conversão
        if (!frm.is_new() && frm.doc.status === 'Aprovado' && frappe.model.can_create('Ordem De Servico')) {
            frm.add_custom_button('Criar Ordem de Serviço', () => {
                frappe.model.open_mapped_doc({
                    method: 'ogun.ogun.doctype.orcamento.orcamento.make_ordem_de_servico',
                    frm: frm,
                });
            });
        }
    },
});