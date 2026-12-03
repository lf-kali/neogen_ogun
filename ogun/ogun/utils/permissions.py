# ogun/ogun/utils/permissions.py
"""
RBAC do Ogun.

Papéis:
- Gestor:   vê e altera todos os documentos; sem acesso a DocTypes/sistema
            (isso fica com o System Manager).
- Técnico:  só lê/modifica Ordens de Serviço "Em andamento" atribuídas a ele;
            só pode mudar o status para "Finalizada". Outras mudanças de status
            passam por uma Solicitacao Status OS, analisada pelo Gestor.
- Vendedor: CRUD completo de Orçamentos.

As permissões por DocType ficam nos JSONs (DocPerm). Aqui ficam só as regras
que dependem do conteúdo do documento (linha) e os helpers de papel.
"""

import frappe

GESTOR = "Gestor"
TECNICO = "Técnico"
VENDEDOR = "Vendedor"

OS_DOCTYPE = "Ordem De Servico"
STATUS_EM_ANDAMENTO = "Em andamento"
STATUS_FINALIZADA = "Finalizada"


def ensure_user_has_role(user: str, role: str, field_label: str = "usuário") -> None:
    """
    Garante que o usuário informado possui a Role indicada.
    Lança frappe.throw (interrompe o save) caso contrário.
    """
    if role not in frappe.get_roles(user):
        frappe.throw(f"O {field_label} '{user}' não possui a Role '{role}'.")


def is_gestor(user: str | None = None) -> bool:
    """Gestor, System Manager ou Administrator (que tem todos os papéis)."""
    roles = frappe.get_roles(user or frappe.session.user)
    return GESTOR in roles or "System Manager" in roles


def is_tecnico_only(user: str | None = None) -> bool:
    """Técnico sem nenhum papel superior: é quem sofre as restrições de linha."""
    user = user or frappe.session.user
    return TECNICO in frappe.get_roles(user) and not is_gestor(user)


# ─── Ordem de Serviço: restrições de linha do Técnico ────────────────────────


def os_permission_query_conditions(user: str | None = None) -> str:
    """
    Hook permission_query_conditions: nas listagens, o Técnico só enxerga
    OS "Em andamento" atribuídas a ele.
    """
    user = user or frappe.session.user
    if not is_tecnico_only(user):
        return ""

    return (
        f"(`tab{OS_DOCTYPE}`.`tecnico_responsavel` = {frappe.db.escape(user)} "
        f"AND `tab{OS_DOCTYPE}`.`status` = {frappe.db.escape(STATUS_EM_ANDAMENTO)})"
    )


def os_has_permission(doc, ptype=None, user=None, **kwargs):
    """
    Hook has_permission: mesma regra, para acesso a um documento específico.

    A checagem usa o estado SALVO no banco (e não o doc em memória), senão o
    Técnico não conseguiria salvar a mudança para "Finalizada": no momento do
    save o doc em memória já tem o status novo.

    Só nega (False). True significa "sem objeção": quem concede de fato é a
    DocPerm. Não retornar None: em algumas versões do Frappe None conta como
    negação.
    """
    user = user or frappe.session.user
    if not is_tecnico_only(user):
        return True

    name = doc.get("name") if hasattr(doc, "get") else getattr(doc, "name", None)
    saved = name and frappe.db.get_value(
        OS_DOCTYPE, name, ["status", "tecnico_responsavel"], as_dict=True
    )
    if not saved:
        return True  # documento novo: a DocPerm (sem create para Técnico) decide

    if saved.tecnico_responsavel != user or saved.status != STATUS_EM_ANDAMENTO:
        return False

    return True


def validate_tecnico_changes(doc) -> None:
    """
    Chamado no validate da OS. Para o Técnico:
    - não troca o técnico responsável;
    - só pode mudar o status para "Finalizada".
    """
    if not is_tecnico_only():
        return

    if doc.is_new():
        frappe.throw("Técnicos não podem criar Ordens de Serviço.", frappe.PermissionError)

    before = doc.get_doc_before_save()
    if not before:
        return

    if doc.tecnico_responsavel != before.tecnico_responsavel:
        frappe.throw(
            "Apenas o Gestor pode alterar o técnico responsável.", frappe.PermissionError
        )

    if doc.status != before.status and doc.status != STATUS_FINALIZADA:
        frappe.throw(
            f"Técnicos só podem mudar o status para '{STATUS_FINALIZADA}'. "
            "Para outros status, use 'Solicitar mudança de status'.",
            frappe.PermissionError,
        )


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def tecnico_query(doctype, txt, searchfield, start, page_len, filters):
    """
    Search query de Link -> User restrita a usuários ativos com a Role Técnico.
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
                    AND hr.role = %(role)s
            )
            AND (u.name LIKE %(like)s OR u.full_name LIKE %(like)s)
        ORDER BY u.full_name
        LIMIT %(start)s, %(page_len)s
        """,
        {"role": TECNICO, "like": like, "start": int(start), "page_len": int(page_len)},
    )
