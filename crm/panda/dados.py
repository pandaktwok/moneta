"""Dados da Moneta para a visao geral e o relatorio da instituicao no Janus.

O Janus pede com um passe assinado (publico "pandaproject-dados"). Valem as mesmas contas do
painel do programa: previsto pelo vencimento da parcela; pago pela data do pagamento (parcelas
fixas) ou de cada lancamento (linhas de valor variavel).
"""
import frappe
from frappe import _

from crm.panda import janus

TAG = "Panda Funding Tag"
# Tags que ja vem prontas; as demais sao criadas por quem usa
TAGS_INICIAIS = ("FIA", "FMI", "Estadual")


def garantir_tags(nomes) -> list[str]:
	"""Cria as tags que faltam (sem diferenciar maiusculas) e devolve todas."""
	existentes = {t.lower() for t in frappe.get_all(TAG, pluck="name")}
	for nome in nomes or []:
		nome = " ".join(str(nome or "").split())[:40]
		if nome and nome.lower() not in existentes:
			frappe.get_doc({"doctype": TAG, "tag_name": nome}).insert(ignore_permissions=True)
			existentes.add(nome.lower())
	return frappe.get_all(TAG, pluck="name", order_by="creation asc")


def _data(valor):
	return str(valor)[:10] if valor else None


def _projetos() -> list[dict]:
	deals = frappe.get_all(
		"CRM Deal",
		fields=["name", "project_name", "edital", "funding_tag", "project_type", "status", "deal_value", "creation", "expected_closure_date"],
		order_by="creation asc",
	)
	encerrados = set(frappe.get_all("CRM Deal Status", {"type": ["in", ["Won", "Lost"]]}, pluck="name"))
	linhas = frappe.get_all("CRM Payment Line", fields=["name", "deal", "supplier", "mode"])
	nomes_linhas = [l.name for l in linhas] or [""]
	parcelas = frappe.get_all(
		"CRM Payment Installment",
		{"parent": ["in", nomes_linhas], "parenttype": "CRM Payment Line"},
		["parent", "number", "due_date", "expected_value", "paid", "paid_value", "paid_on"],
	)
	lancamentos = frappe.get_all(
		"CRM Payment Entry",
		{"parent": ["in", nomes_linhas], "parenttype": "CRM Payment Line"},
		["parent", "installment_number", "supplier", "value", "paid_on"],
	)
	por_linha = {l.name: l for l in linhas}
	gasto_no_mes: dict = {}
	for e in lancamentos:
		chave = (e.parent, e.installment_number)
		gasto_no_mes[chave] = gasto_no_mes.get(chave, 0) + float(e.value or 0)

	out = {
		d.name: {
			"id": d.name,
			"nome": d.project_name or d.name,
			"edital": d.edital or "",
			"tag": d.funding_tag or "",
			"tipo": d.project_type or "",
			"situacao": d.status or "",
			"encerrado": d.status in encerrados,
			"valor": float(d.deal_value or 0),
			"inicio": _data(d.creation),
			"fim": _data(d.expected_closure_date),
			"parcelas": [],
			"pagamentos": [],
		}
		for d in deals
	}
	for p in parcelas:
		linha = por_linha[p.parent]
		if linha.deal not in out:
			continue
		previsto = float(p.expected_value or 0)
		aberto = 0.0 if p.paid else previsto
		if linha.mode == "Variable" and not p.paid:
			aberto = max(previsto - gasto_no_mes.get((p.parent, p.number), 0), 0.0)
		out[linha.deal]["parcelas"].append(
			{"venc": _data(p.due_date), "previsto": previsto, "aberto": aberto, "fornecedor": (linha.supplier or "").strip()}
		)
		if linha.mode != "Variable" and p.paid and p.paid_on:
			out[linha.deal]["pagamentos"].append(
				{"data": _data(p.paid_on), "valor": float(p.paid_value or 0), "fornecedor": (linha.supplier or "").strip()}
			)
	for e in lancamentos:
		linha = por_linha[e.parent]
		if linha.deal in out and e.paid_on:
			out[linha.deal]["pagamentos"].append(
				{"data": _data(e.paid_on), "valor": float(e.value or 0), "fornecedor": (e.supplier or linha.supplier or "").strip()}
			)
	return list(out.values())


@frappe.whitelist(allow_guest=True, methods=["POST"])
def exportar(token: str = ""):
	"""Projetos, tags e movimento financeiro. Recebe tambem as tags do Janus, para as duas listas ficarem iguais."""
	claims = janus._conferir(token, "pandaproject-dados")
	if claims.get("tags") is not None and not isinstance(claims["tags"], list):
		frappe.throw(_("Entrada inválida."), frappe.AuthenticationError)
	tags = garantir_tags(claims.get("tags"))
	dados = {"tags": tags, "projetos": _projetos()}
	frappe.db.commit()
	return dados
