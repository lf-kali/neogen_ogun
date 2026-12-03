import frappe
from frappe.utils import flt

# Nomes aceitos para a Price List padrão, em ordem de preferência.
# Se nenhuma existir no site, cai na Price List de Selling Settings.
DEFAULT_PRICE_LISTS = ("Venda Padrão", "Padrão")


def get_default_price_list():
    """Price List padrão do Ogun, ou None se o site não tiver nenhuma."""
    for name in DEFAULT_PRICE_LISTS:
        if frappe.db.exists("Price List", name):
            return name

    return frappe.db.get_single_value("Selling Settings", "selling_price_list") or None


@frappe.whitelist()
def get_item_rate(item_code):
    """Usado pelo client (service_items.js) para preencher o rate ao escolher o item."""
    price_list = get_default_price_list()
    if not price_list:
        return 0
    return ItemPriceResolver(price_list).get_rate(item_code)


class ItemPriceResolver:
    """
    Resolve o preço de um item numa Price List específica.

    Ponto único de expansão: quando você precisar de lógica mais
    sofisticada (preço por grupo de cliente, promoções, regras por
    company, etc), é aqui que entra uma nova estratégia — sem tocar
    nos controllers dos doctypes que consomem isso.
    """

    def __init__(self, price_list):
        self.price_list = price_list

    def get_rate(self, item_code):
        if not item_code:
            return 0

        rate = frappe.db.get_value(
            "Item Price",
            {"item_code": item_code, "price_list": self.price_list},
            "price_list_rate",
        )
        return flt(rate)