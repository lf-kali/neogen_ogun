import frappe


def execute():
	"""Renomeia o fieldname `acessórios_entregues` -> `acessorios_entregues`.

	Campos Table não têm coluna no pai; o vínculo fica em `parentfield`
	nas linhas da child table.
	"""
	frappe.db.sql(
		"""
		UPDATE `tabAcessorio Cliente`
		SET parentfield = 'acessorios_entregues'
		WHERE parentfield = 'acessórios_entregues'
			AND parenttype IN ('Orcamento', 'Ordem De Servico')
		"""
	)
