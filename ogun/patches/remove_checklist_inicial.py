import frappe


def execute():
	"""Remove o DocType Checklist Inicial (child table sem uso).

	O checklist real vive como campos dentro de Orçamento e Ordem de Serviço.
	Apagar a pasta do app não remove o DocType do banco dos sites existentes.
	"""
	if frappe.db.exists("DocType", "Checklist Inicial"):
		frappe.delete_doc("DocType", "Checklist Inicial", force=True, ignore_missing=True)
