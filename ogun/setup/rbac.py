import frappe

from ogun.ogun.utils.permissions import TECNICO, VENDEDOR

# Permissões dos papéis do Ogun em DocTypes do ERPNext/Frappe.
# (As dos DocTypes do próprio Ogun ficam nos JSONs de cada DocType.)
#
# Cada direito é fixado explicitamente: a regra criada por add_permission
# herda os defaults do DocPerm (report, export, print, email, share...), e o
# que não está listado aqui é revogado.
ALL_RIGHTS = (
	"select", "read", "write", "create", "delete",
	"report", "export", "import", "print", "email", "share",
)

LINK = ("select",)  # só aparece na busca de campos Link
READ = ("select", "read")
EDIT = ("select", "read", "write", "create", "report", "print", "email")
CRUD = (*EDIT, "delete")

ERPNEXT_GRANTS = {
	# Links de Cliente e Item na Ordem de Serviço
	TECNICO: {
		"Customer": READ,
		"Item": READ,
	},
	VENDEDOR: {
		# Orçamento
		"Item": READ,
		# CRM: funil (Lead -> Oportunidade -> Cliente) e contatos.
		# Cliente sem delete: é cadastro com histórico financeiro.
		"Customer": EDIT,
		"Lead": CRUD,
		"Opportunity": CRUD,
		"Prospect": CRUD,
		"Contact": CRUD,
		"Address": CRUD,
		# Cadastros auxiliares usados nos campos Link do CRM (só leitura)
		"Campaign": READ,
		"Customer Group": READ,
		"Territory": READ,
		"Industry Type": READ,
		"Market Segment": READ,
		"Opportunity Type": READ,
		"Sales Stage": READ,
		"Lead Source": READ,
		"UTM Source": READ,
		"Company": LINK,
	},
}


def grant_erpnext_permissions():
	"""Aplica ERPNEXT_GRANTS (idempotente; roda no install e em todo migrate).

	Usa o mesmo caminho do Role Permissions Manager (`add_permission`), que
	primeiro copia as DocPerms padrão do DocType para Custom DocPerm. Assim as
	permissões originais do ERPNext são preservadas e só a regra do papel é
	acrescentada. (Criar um Custom DocPerm "solto" faria o Frappe ignorar
	todas as permissões padrão daquele DocType.)

	DocTypes que não existem na versão instalada são ignorados.
	"""
	from frappe.permissions import add_permission, update_permission_property

	for role, grants in ERPNEXT_GRANTS.items():
		if not frappe.db.exists("Role", role):
			continue

		for doctype, rights in grants.items():
			if not frappe.db.exists("DocType", doctype):
				continue
			try:
				add_permission(doctype, role, 0)
				for right in ALL_RIGHTS:
					update_permission_property(doctype, role, 0, right, int(right in rights))
			except Exception:
				frappe.log_error(title=f"Ogun RBAC: falha ao aplicar permissões de {doctype} para {role}")
