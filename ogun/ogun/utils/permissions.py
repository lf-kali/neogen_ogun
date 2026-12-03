# ogun/ogun/utils/permissions.py

import frappe


def ensure_user_has_role(user: str, role: str, field_label: str = "usuário") -> None:
    """
    Garante que o usuário informado possui a Role indicada.
    Lança frappe.throw (interrompe o save) caso contrário.

    Uso típico: validar campos Link -> User que representam um papel
    específico no fluxo (ex: técnico responsável, aprovador, etc.).
    """
    if role not in frappe.get_roles(user):
        frappe.throw(
            f"O {field_label} '{user}' não possui a Role '{role}'."
        )


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def tecnico_query(doctype, txt, searchfield, start, page_len, filters):
    """
    Search query de Link -> User restrita a usuários ativos com a Role Tecnico.
    (User não tem um campo `role` simples; a Role fica na child table Has Role,
    então um link_filters comum não funciona.)
    """
    like = f"%{txt}%"
    return frappe.db.sql(
        """
        SELECT u.name, u.full_name
        FROM `tabUser` u
        WHERE u.enabled = 1
            AND u.name NOT IN ('Administrator', 'Guest')
            AND EXISTS (
                SELECT 1 FROM `tabHas Role` hr
                WHERE hr.parent = u.name
                    AND hr.parenttype = 'User'
                    AND hr.role = 'Tecnico'
            )
            AND (u.name LIKE %(like)s OR u.full_name LIKE %(like)s)
        ORDER BY u.full_name
        LIMIT %(start)s, %(page_len)s
        """,
        {"like": like, "start": int(start), "page_len": int(page_len)},
    )
