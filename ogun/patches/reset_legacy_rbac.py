import frappe

OLD_ROLE = "Tecnico"


def execute():
	"""Remove o RBAC antigo (role Tecnico e tudo que dependia dela).

	Roda antes do sync dos DocTypes. Os papéis novos (Gestor, Técnico,
	Vendedor) são criados pelo sync/fixtures. Atenção: no MariaDB o collation
	trata "Tecnico" e "Técnico" como o mesmo nome, por isso o papel antigo
	precisa ser apagado ANTES de o novo existir.
	"""
	# só prossegue se o nome armazenado for exatamente o antigo (sem acento)
	if frappe.db.get_value("Role", OLD_ROLE, "name") != OLD_ROLE:
		return

	# 1. Usuários que usavam os perfis antigos: solta perfis e limpa o que eles copiaram
	profile_roles = frappe.get_all(
		"Has Role", filters={"parent": OLD_ROLE, "parenttype": "Role Profile"}, pluck="role"
	)
	for user in frappe.get_all("User", filters={"role_profile_name": OLD_ROLE}, pluck="name"):
		if profile_roles:
			frappe.db.delete(
				"Has Role", {"parent": user, "parenttype": "User", "role": ["in", profile_roles]}
			)
		frappe.db.set_value("User", user, "role_profile_name", None, update_modified=False)

	for user in frappe.get_all("User", filters={"module_profile": OLD_ROLE}, pluck="name"):
		frappe.db.delete("Block Module", {"parent": user, "parenttype": "User"})
		frappe.db.set_value("User", user, "module_profile", None, update_modified=False)

	# 2. Perfis antigos
	frappe.delete_doc("Role Profile", OLD_ROLE, force=True, ignore_missing=True)
	frappe.delete_doc("Module Profile", OLD_ROLE, force=True, ignore_missing=True)

	# 3. Custom DocPerm do papel: volta cada DocType às permissões padrão
	from frappe.permissions import reset_perms

	parents = set(frappe.get_all("Custom DocPerm", filters={"role": OLD_ROLE}, pluck="parent"))
	for doctype in parents:
		if frappe.db.exists("DocType", doctype):
			reset_perms(doctype)
		else:  # ex.: "Ordem de Servico" (nome antigo do DocType)
			frappe.db.delete("Custom DocPerm", {"parent": doctype})

	# 4. O papel em si, com suas atribuições
	frappe.db.delete("Has Role", {"role": OLD_ROLE})
	frappe.db.delete("DocPerm", {"role": OLD_ROLE})
	frappe.delete_doc("Role", OLD_ROLE, force=True, ignore_missing=True)
	frappe.clear_cache()
