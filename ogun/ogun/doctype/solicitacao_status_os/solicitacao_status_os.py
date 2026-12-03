# Copyright (c) 2026, NeoGen and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime

from ogun.ogun.utils.permissions import (
    OS_DOCTYPE,
    STATUS_EM_ANDAMENTO,
    is_gestor,
    is_tecnico_only,
)


class SolicitacaoStatusOS(Document):
    """
    Pedido de mudança de status de uma OS feito pelo Técnico (que só pode
    finalizar). O Gestor aprova (aplica o status na OS) ou rejeita.
    """

    def validate(self):
        if self.is_new():
            self.validate_nova_solicitacao()

    def validate_nova_solicitacao(self):
        os_doc = frappe.db.get_value(
            OS_DOCTYPE,
            self.ordem_de_servico,
            ["status", "tecnico_responsavel"],
            as_dict=True,
        )

        if is_tecnico_only():
            if os_doc.tecnico_responsavel != frappe.session.user:
                frappe.throw("Você só pode solicitar mudanças em suas próprias Ordens de Serviço.")
            if os_doc.status != STATUS_EM_ANDAMENTO:
                frappe.throw("Só é possível solicitar mudança de OS que estejam em andamento.")

        if self.status_solicitado == os_doc.status:
            frappe.throw("A OS já está nesse status.")

        pendente = frappe.db.exists(
            "Solicitacao Status OS",
            {"ordem_de_servico": self.ordem_de_servico, "situacao": "Pendente"},
        )
        if pendente:
            frappe.throw(f"Já existe uma solicitação pendente para esta OS: {pendente}.")

        self.solicitante = frappe.session.user
        self.status_atual = os_doc.status
        self.situacao = "Pendente"

    def _check_pode_analisar(self):
        if not is_gestor():
            frappe.throw("Apenas o Gestor pode analisar solicitações.", frappe.PermissionError)
        if self.situacao != "Pendente":
            frappe.throw("Esta solicitação já foi analisada.")

    def _registrar_analise(self, situacao, resposta=None):
        self.situacao = situacao
        self.resposta = resposta
        self.gestor = frappe.session.user
        self.analisada_em = now_datetime()
        self.save()

    @frappe.whitelist()
    def aprovar(self, resposta=None):
        self._check_pode_analisar()

        os_doc = frappe.get_doc(OS_DOCTYPE, self.ordem_de_servico)
        if os_doc.status != self.status_atual:
            frappe.throw(
                f"O status da OS mudou desde a solicitação (agora: {os_doc.status}). "
                "Rejeite esta solicitação e peça uma nova."
            )

        os_doc.status = self.status_solicitado
        os_doc.save()
        self._registrar_analise("Aprovada", resposta)

    @frappe.whitelist()
    def rejeitar(self, resposta):
        self._check_pode_analisar()
        if not resposta:
            frappe.throw("Informe o motivo da rejeição.")
        self._registrar_analise("Rejeitada", resposta)
