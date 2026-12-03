def get_data(data=None):
    data = data or {}

    data.setdefault("transactions", [])
    data.setdefault("non_standard_fieldnames", {})

    data["transactions"].append({
        "label": "Dispositivos",
        "items": ["Celular", "Notebook"],
    })

    # Orçamento e OS apontam para o cliente pelo campo `cliente`,
    # não pelo `customer` esperado pelo dashboard padrão.
    data["non_standard_fieldnames"].update({
        "Orcamento": "cliente",
        "Ordem De Servico": "cliente",
    })
    data["transactions"].append({
        "label": "Bancada",
        "items": ["Orcamento", "Ordem De Servico"],
    })

    return data
