import frappe

from ogun.ogun.utils.permissions import TECNICO, VENDEDOR

# DocTypes do ERPNext que Técnico e Vendedor precisam LER (links de Cliente e
# Item nos documentos de bancada/orçamento). Somente leitura.
#
# A regra criada por add_permission herda os defaults do DocPerm (report,
# export, print, email, share...). Aqui cada direito é fixado explicitamente.
GRANTED_RIGHTS = ("select", "read")
REVOKED_RIGHTS = ("write", "create", "delete", "report", "export", "import", "print", "email", "share")

READ_ONLY_GRANTS = {
	"Customer": (TECNICO, VENDEDOR),
	"Item": (TECNICO, VENDEDOR),
}


def grant_erpnext_read_access():
	"""Concede leitura de Customer/Item aos papéis do Ogun (idempotente).

	Usa o mesmo caminho do Role Permissions Manager (`add_permission`), que
	primeiro copia as DocPerms padrão do DocType para Custom DocPerm. Assim as
	permissões originais do ERPNext são preservadas e apenas a leitura é
	acrescentada. (Criar um Custom DocPerm "solto" faria o Frappe ignorar
	todas as permissões padrão daquele DocType.)
	"""
	from frappe.permissions import add_permission, update_permission_property

	for doctype, roles in READ_ONLY_GRANTS.items():
		if not frappe.db.exists("DocType", doctype):
			continue

		for role in roles:
			if not frappe.db.exists("Role", role):
				continue
			try:
				add_permission(doctype, role, 0)
				for right in GRANTED_RIGHTS:
					update_permission_property(doctype, role, 0, right, 1)
				for right in REVOKED_RIGHTS:
					update_permission_property(doctype, role, 0, right, 0)
			except Exception:
				frappe.log_error(title=f"Ogun RBAC: falha ao conceder leitura de {doctype} a {role}")
