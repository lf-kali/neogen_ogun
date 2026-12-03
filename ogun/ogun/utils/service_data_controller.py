import frappe
from frappe.model.document import Document
from frappe.utils import flt

from ogun.ogun.utils.pricing import ItemPriceResolver

# Nomes aceitos para a Price List padrão, em ordem de preferência.
# Se nenhuma existir no site, cai na Price List de Selling Settings.
DEFAULT_PRICE_LISTS = ("Venda Padrão", "Padrão")


class ServiceDataController(Document):
    """
    Classe base compartilhada entre Orçamento e Ordem de Serviço.
    Centraliza cálculo de totais, resolução de preço e validações
    comuns aos dois documentos. Documentos filhos devem chamar
    super().validate() explicitamente.
    """

    def validate(self):
        self.set_missing_rates()
        self.calculate_totals()
        self.validate_itens_nao_vazio()

    def set_missing_rates(self):
        """
        Se o rate de um item não veio preenchido na requisição,
        busca o valor na Price List configurada — mesma lógica que
        o Client Script já faz no client side, agora espelhada aqui
        pra cobrir criação via API/import, sem depender do form aberto.
        """
        price_list = self.get_price_list()
        if not price_list:
            return

        resolver = ItemPriceResolver(price_list)

        for item in self.itens:
            # .get() em vez de .rate: o campo pode nem existir no dict
            # recebido, não só estar vazio/zerado
            if not item.get("rate"):
                item.rate = resolver.get_rate(item.get("item_code"))

    def get_price_list(self):
        """
        Ponto de extensão: doctypes filhos (ou o próprio documento,
        no futuro, via um campo `price_list` no formulário) podem
        sobrescrever isso pra escolher a lista dinamicamente — por
        tipo de cliente, por company, etc.

        Por padrão usa a primeira Price List existente de
        DEFAULT_PRICE_LISTS; se nenhuma existir, usa a lista de
        Selling Settings. Sem nenhuma, avisa o usuário em vez de
        zerar os preços em silêncio.
        """
        for name in DEFAULT_PRICE_LISTS:
            if frappe.db.exists("Price List", name):
                return name

        fallback = frappe.db.get_single_value("Selling Settings", "selling_price_list")
        if fallback:
            return fallback

        frappe.msgprint(
            "Nenhuma Price List padrão encontrada ("
            + ", ".join(DEFAULT_PRICE_LISTS)
            + "). Os valores dos itens não serão preenchidos automaticamente.",
            alert=True,
            indicator="orange",
        )
        return None

    def calculate_totals(self):
        """
        Recalcula amount de cada item e o total do documento.
        """
        total = 0
        for item in self.itens:
            item.amount = flt(item.qty) * flt(item.rate)
            total += item.amount

        self.total = total

    def validate_itens_nao_vazio(self):
        """
        Regra comum: nenhum documento de serviço pode ser salvo sem
        pelo menos 1 item.
        """
        if not self.itens:
            frappe.throw("Adicione ao menos um item antes de salvar.")