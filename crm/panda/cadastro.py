"""Cadastro do fornecedor: painel do contato no chat (WhatsApp / Instagram) e ficha em Contatos.

- Liga a conversa a um contato e marca esse contato como Fornecedor.
- Mostra o que falta no cadastro; a pessoa escolhe os itens e o programa manda a mensagem pedindo.
- Le as respostas e SUGERE o que encontrou (CPF/CNPJ, e-mail, "a chave PIX e o CNPJ/celular").
  Nada e gravado sozinho: quem atende confere e clica em salvar.

Obrigatorios: nome/razao social, CPF ou CNPJ, e-mail, telefone, genero, endereco e chave PIX.
Opcionais: nome fantasia e redes sociais (WhatsApp e Telegram contam como telefone, nao como rede).
"""
import re

import frappe
from frappe import _
from frappe.utils import validate_email_address

from crm.panda import chat
from crm.panda import contatos as ct

CONV, MSG = chat.CONV, chat.MSG
ORG_PADRAO = "Sociedade Cultural Cruzeiro do Sul"
CHAVE_ORG = "panda_org_name"

GENEROS = ["Empresa", "Masculino", "Feminino"]
# tipo da chave PIX: "Documento" e "Telefone" copiam o valor do proprio cadastro
PIX_TIPOS = ["Documento", "Telefone", "E-mail", "Outra"]
PIX_ROTULO = {"Documento": "CPF/CNPJ", "Telefone": "Telefone", "E-mail": "E-mail", "Outra": "Outra chave"}

# chave, rotulo na tela, como o item e pedido na mensagem, obrigatorio
CAMPOS = [
	("nome", "Nome ou razão social", "Nome completo ou razão social", True),
	("fantasia", "Nome fantasia", "Nome fantasia (se tiver)", False),
	("documento", "CPF ou CNPJ", "CPF ou CNPJ", True),
	("email", "E-mail", "E-mail", True),
	("telefone", "Telefone", "Telefone para contato", True),
	("genero", "Gênero", "É empresa ou pessoa física? (empresa, masculino ou feminino)", True),
	("endereco", "Endereço", "Endereço completo (rua, número, bairro, cidade e CEP)", True),
	("pix", "Chave PIX", "Chave PIX (se for o CPF/CNPJ ou o celular, é só dizer)", True),
	("redes", "Redes sociais", "Redes sociais, se tiver (Instagram, Facebook, X, YouTube, Spotify ou outra)", False),
]
ROTULO = {c[0]: c[1] for c in CAMPOS}
PEDIDO = {c[0]: c[2] for c in CAMPOS}
OBRIGATORIO = {c[0]: c[3] for c in CAMPOS}

# rede social -> campo no contato
REDES = [
	("instagram", "Instagram", "panda_instagram"),
	("facebook", "Facebook", "panda_facebook"),
	("x", "X", "panda_x"),
	("youtube", "YouTube", "panda_youtube"),
	("spotify", "Spotify", "panda_spotify"),
	("outra", "Outra", "panda_rede_outra"),
]


def _org() -> str:
	return frappe.db.get_default(CHAVE_ORG) or ORG_PADRAO


def _conv(conversation: str):
	chat._interno()
	return frappe.get_doc(CONV, conversation)


def _valores(contato: str) -> dict:
	c = frappe.get_doc("Contact", contato)
	d = ct._dados_basicos([contato])
	nome = " ".join(x for x in (c.first_name, c.last_name) if x).strip()
	v = {
		"nome": "" if chat._eh_placeholder(nome) else nome,
		"fantasia": c.get("panda_fantasia") or "",
		"documento": c.get("panda_documento") or "",
		"email": d["mail"].get(contato, ""),
		"telefone": ct.telefone_br(d["tel"].get(contato, "")),
		"genero": c.get("panda_genero") or "",
		"endereco": c.get("panda_endereco") or "",
		"pix_tipo": c.get("panda_pix_tipo") or ("Outra" if c.get("panda_pix") else ""),
		"redes": {k: c.get(campo) or "" for k, _r, campo in REDES},
	}
	# a chave PIX "e o CNPJ" / "e o celular" acompanha o cadastro: muda junto se o dado mudar
	v["pix"] = {"Documento": v["documento"], "Telefone": v["telefone"], "E-mail": v["email"]}.get(v["pix_tipo"], c.get("panda_pix") or "")
	return v


def _vazio(valores: dict, k: str) -> bool:
	return not any(valores["redes"].values()) if k == "redes" else not valores[k]


def _ficha(contato: str) -> dict:
	"""Dados do cadastro de um contato, prontos para a tela."""
	c = frappe.db.get_value("Contact", contato, ["name", "full_name", "image", "panda_origem"], as_dict=True)
	v = _valores(contato)
	origens = ct.origens_de(c.panda_origem)
	return {
		"contact": c.name,
		"full_name": c.full_name,
		"image": c.image,
		"origins": origens,
		"is_supplier": "Fornecedor" in origens,
		"values": v,
		"genders": GENEROS,
		"pix_types": [{"value": t, "label": PIX_ROTULO[t]} for t in PIX_TIPOS],
		"networks": [{"key": k, "label": r, "value": v["redes"][k]} for k, r, _c in REDES],
		"fields": [{"key": k, "label": ROTULO[k], "required": OBRIGATORIO[k]} for k in ROTULO],
		"missing": [{"key": k, "label": ROTULO[k], "required": OBRIGATORIO[k]} for k in ROTULO if _vazio(v, k)],
		"missing_required": sum(1 for k in ROTULO if OBRIGATORIO[k] and _vazio(v, k)),
	}


# ------------------------------------------------------------ leitura das respostas
def _cpf_ok(d: str) -> bool:
	if len(d) != 11 or d == d[0] * 11:
		return False
	for n in (9, 10):
		s = sum(int(d[i]) * (n + 1 - i) for i in range(n))
		if (s * 10) % 11 % 10 != int(d[n]):
			return False
	return True


def _cnpj_ok(d: str) -> bool:
	if len(d) != 14 or d == d[0] * 14:
		return False
	for n in (12, 13):
		pesos = list(range(n - 7, 1, -1)) + list(range(9, 1, -1))
		r = sum(int(d[i]) * pesos[i] for i in range(n)) % 11
		if (0 if r < 2 else 11 - r) != int(d[n]):
			return False
	return True


def _formatar_doc(d: str) -> str:
	if len(d) == 11:
		return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
	return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


_PIX_FALA = (
	(r"pix\b.{0,30}?\b(cnpj|cpf)\b", "Documento"),
	(r"pix\b.{0,30}?\b(celular|telefone|fone|whats\w*|zap|n[uú]mero)\b", "Telefone"),
	(r"pix\b.{0,30}?\be-?mail\b", "E-mail"),
)


def extrair(texto: str) -> dict:
	"""Acha num texto livre: CPF/CNPJ (digito verificador valido), e-mail e frases como
	'a chave pix e o cnpj' / 'pix e o celular' (devolve o TIPO da chave em pix_tipo)."""
	texto = texto or ""
	out = {}
	m = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", texto)
	if m and validate_email_address(m.group(0)):
		out["email"] = m.group(0).lower()
	for bruto in re.findall(r"\d[\d.\-/ ]{9,18}\d", texto):
		d = re.sub(r"\D", "", bruto)
		if _cpf_ok(d) or _cnpj_ok(d):
			out["documento"] = _formatar_doc(d)
			break
	for padrao, tipo in _PIX_FALA:
		if re.search(padrao, texto, re.I | re.S):
			out["pix_tipo"] = tipo
			break
	return out


def _sugestoes(conversation: str, valores: dict) -> list:
	"""Dados achados nas mensagens recebidas, so para os campos ainda vazios (a mais recente vale)."""
	achados = {}
	for m in frappe.get_all(
		MSG, {"conversation": conversation, "direction": "In"}, ["text"], order_by="sent_at desc", limit_page_length=40
	):
		for k, v in extrair(m.text or "").items():
			achados.setdefault(k, v)
	out = []
	for k in ("documento", "email"):
		if achados.get(k) and not valores[k]:
			out.append({"key": k, "label": ROTULO[k], "value": achados[k], "data": {k: achados[k]}})
	tipo = achados.get("pix_tipo")
	if tipo and not valores["pix"]:
		origem = {"Documento": "documento", "Telefone": "telefone", "E-mail": "email"}[tipo]
		atual = valores[origem] or achados.get(origem) or ""
		out.append(
			{
				"key": "pix",
				"label": ROTULO["pix"],
				"value": f"{PIX_ROTULO[tipo]}" + (f" — {atual}" if atual else " (ainda não informado)"),
				"data": {"pix_tipo": tipo},
			}
		)
	return out


# ------------------------------------------------------------ cartao (chat)
@frappe.whitelist()
def get_card(conversation: str):
	conv = _conv(conversation)
	base = {
		"conversation": conv.name,
		"channel": conv.channel,
		"title": conv.title,
		"number": ct.telefone_br(chat._digitos(conv.external_id)) if conv.channel == "WhatsApp" else "",
		"org": _org(),
		"deal": conv.deal,
		"deal_name": frappe.db.get_value("CRM Deal", conv.deal, "project_name") if conv.deal else None,
		"contact": None,
	}
	if not conv.contact or not frappe.db.exists("Contact", conv.contact):
		return base
	base.update(_ficha(conv.contact))
	base["suggestions"] = _sugestoes(conv.name, base["values"])
	return base


@frappe.whitelist(methods=["POST"])
def link_supplier(conversation: str, contact: str | None = None):
	"""Liga a conversa a um contato escolhido (ou cria um a partir da conversa) e marca como Fornecedor."""
	conv = _conv(conversation)
	numero = chat._digitos(conv.external_id) if conv.channel == "WhatsApp" and not (conv.external_id or "").endswith("@lid") else ""
	if contact:
		if not frappe.db.exists("Contact", contact):
			frappe.throw(_("Contato não encontrado"))
	else:
		contact = conv.contact or (ct.achar_contato(numero) if numero else None)
		if not contact:
			contact = ct.criar_contato(conv.title or numero, numero, "", conv.channel)
	ct.adicionar_origem(contact, "Fornecedor")
	frappe.db.set_value(CONV, conv.name, "contact", contact)
	if numero and not frappe.db.get_value("Contact", contact, "image"):
		# a foto vem do WhatsApp em segundo plano; se nao houver conexao, so fica sem foto
		frappe.enqueue("crm.panda.chat._salvar_foto_job", queue="short", contato=contact, numero=numero, enqueue_after_commit=True)
	return get_card(conv.name)


@frappe.whitelist(methods=["POST"])
def unlink(conversation: str):
	"""Solta a conversa do contato. O contato e os dados dele continuam existindo."""
	conv = _conv(conversation)
	frappe.db.set_value(CONV, conv.name, "contact", None)
	return get_card(conv.name)


def _salvar(contato: str, data: dict):
	"""Grava os campos enviados. Campo ausente nao e alterado; e-mail/telefone em branco nao apagam nada."""
	c = frappe.get_doc("Contact", contato)
	if "nome" in data:
		nome = (data["nome"] or "").strip()
		if not nome:
			frappe.throw(_("O nome não pode ficar vazio"))
		c.first_name, c.middle_name, c.last_name = nome[:140], "", ""
	if "fantasia" in data:
		c.panda_fantasia = (data["fantasia"] or "").strip()[:140]
	if "documento" in data:
		doc = (data["documento"] or "").strip()
		d = re.sub(r"\D", "", doc)
		if doc and not (_cpf_ok(d) or _cnpj_ok(d)):
			frappe.throw(_("CPF ou CNPJ inválido"))
		c.panda_documento = _formatar_doc(d) if doc else ""
	if "genero" in data:
		g = (data["genero"] or "").strip()
		if g and g not in GENEROS:
			frappe.throw(_("Gênero inválido"))
		c.panda_genero = g
	if "endereco" in data:
		c.panda_endereco = (data["endereco"] or "").strip()[:500]
	if "pix_tipo" in data:
		tipo = (data["pix_tipo"] or "").strip()
		if tipo and tipo not in PIX_TIPOS:
			frappe.throw(_("Tipo de chave PIX inválido"))
		c.panda_pix_tipo = tipo
		if tipo != "Outra":
			c.panda_pix = ""  # o valor vem do proprio cadastro (CPF/CNPJ, telefone ou e-mail)
	if "pix" in data and (data.get("pix_tipo") or c.get("panda_pix_tipo") or "Outra") == "Outra":
		c.panda_pix = (data["pix"] or "").strip()[:140]
		if c.panda_pix and not c.get("panda_pix_tipo"):
			c.panda_pix_tipo = "Outra"
	if "redes" in data:
		redes = data["redes"] or {}
		for k, _r, campo in REDES:
			if k in redes:
				c.set(campo, (redes[k] or "").strip()[:200])
	if "email" in data:
		email = (data["email"] or "").strip().lower()
		if email and not validate_email_address(email):
			frappe.throw(_("E-mail inválido"))
		outro = email and frappe.db.get_value("Contact Email", {"email_id": email, "parenttype": "Contact", "parent": ["!=", c.name]}, "parent")
		if outro:
			frappe.throw(_("Este e-mail já está em outro contato"))
		if email and not any(e.email_id == email for e in c.email_ids):
			for e in c.email_ids:
				e.is_primary = 0
			c.append("email_ids", {"email_id": email, "is_primary": 1})
	if "telefone" in data:
		tel = ct.telefone_normalizado(data["telefone"])
		if (data["telefone"] or "").strip() and not tel:
			frappe.throw(_("Telefone inválido"))
		if tel and not any(ct.mesmo_telefone(p.phone, tel) for p in c.phone_nos):
			for p in c.phone_nos:
				p.is_primary_mobile_no = 0
			c.append("phone_nos", {"phone": tel, "is_primary_mobile_no": 1})
	c.save(ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def save_card(conversation: str, data):
	"""Grava pelo painel do chat (campos preenchidos ou uma sugestao aceita)."""
	conv = _conv(conversation)
	if not conv.contact:
		frappe.throw(_("Vincule a conversa a um contato primeiro"))
	_salvar(conv.contact, frappe.parse_json(data) or {})
	return get_card(conv.name)


# ------------------------------------------------------------ ficha em Contatos
@frappe.whitelist()
def get_cadastro(contact: str):
	frappe.has_permission("Contact", "read", contact, throw=True)
	return _ficha(contact)


@frappe.whitelist(methods=["POST"])
def save_cadastro(contact: str, data):
	frappe.has_permission("Contact", "write", contact, throw=True)
	_salvar(contact, frappe.parse_json(data) or {})
	return _ficha(contact)


# ------------------------------------------------------------ pedido de cadastro
def montar_pedido(fields: list, org: str | None = None) -> str:
	itens = [PEDIDO[k] for k in ROTULO if k in fields]
	if not itens:
		frappe.throw(_("Marque ao menos um item"))
	linhas = "\n".join(f"{i}. {t}" for i, t in enumerate(itens, 1))
	return (
		f"Olá! Aqui é da {org or _org()}.\n"
		"Estamos atualizando o seu cadastro de fornecedor/colaborador. "
		"Poderia nos enviar, por favor, os dados abaixo?\n\n"
		f"{linhas}\n\n"
		"Pode responder por aqui mesmo, um item por linha. Obrigado!"
	)


@frappe.whitelist()
def preview_request(fields, org: str | None = None):
	chat._interno()
	return montar_pedido(frappe.parse_json(fields) or [], (org or "").strip() or None)


@frappe.whitelist(methods=["POST"])
def request_data(conversation: str, fields, text: str | None = None, org: str | None = None):
	"""Manda a mensagem pedindo os itens marcados. `text` permite enviar o texto revisado na tela."""
	conv = _conv(conversation)
	fields = frappe.parse_json(fields) or []
	org = (org or "").strip()
	if org and org != _org():
		frappe.db.set_default(CHAVE_ORG, org[:140])
	texto = (text or "").strip() or montar_pedido(fields, org or None)
	chat.send_message(conv.name, texto)
	return {"text": texto}
