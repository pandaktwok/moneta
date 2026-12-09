"""Entrada vinda do Janus (o hub de acesso unico).

O Janus faz o login e manda o navegador para ca com um passe assinado, de curta duracao,
dizendo quem e a pessoa. Este modulo confere o passe, garante que o usuario existe no
PandaProject e abre a sessao dele, sem pedir senha.

Configuracao (uma vez, no site):
    bench --site <site> set-config janus_shared_secret "<mesmo valor do JANUS_SHARED_SECRET do Janus>"

Com a chave configurada, o Janus passa a ser a unica porta: o login por senha e recusado, as telas
de login mandam para o Janus e e o Janus que encerra as sessoes. O endereco usado quando o navegador
ainda nao veio do Janus e o `janus_url` do site:
    bench --site <site> set-config janus_url "https://<endereco do Janus>"
Para manutencao, e so por tempo curto, o login por senha volta com:
    bench --site <site> set-config janus_permitir_senha 1

O `janus_url` tambem define quem pode mostrar a Moneta dentro de uma janela: so aquele endereco
(menus WhatsApp, Instagram e E-mail do Janus). Os dois precisam estar no mesmo dominio (por exemplo
janus.exemplo.org e moneta.exemplo.org), para o navegador manter a sessao dentro da janela.

Sem a chave, a entrada pelo Janus fica desligada e o login normal continua funcionando.
"""
import re
from urllib.parse import unquote, urlparse

import frappe
import jwt
from frappe import _
from frappe.sessions import clear_sessions, delete_session
from frappe.utils.password import update_password
from werkzeug.exceptions import abort
from werkzeug.utils import redirect
from werkzeug.wrappers import Response

from crm.api.user import has_password

# Por quanto tempo se recusa uma sessao encerrada: mais que a validade de qualquer sessao
ENCERRADA_POR = 60 * 60 * 24 * 60
# Papeis de quem usa o programa no dia a dia. Quem administra o Janus recebe tambem System Manager.
PAPEIS_USUARIO = ("Sales User", "Sales Manager")
PAPEL_ADMIN = "System Manager"
# Telas que, para quem nao entrou, levam de volta ao Janus
TELAS = ("/login", "/update-password", "/me", "/app", "/crm")
# Para onde a entrada leva quando o Janus pede uma tela especifica (claim "tela" do passe)
DESTINOS = {
	"whatsapp": "/crm/whatsapp",
	"instagram": "/crm/instagram",
	"email": "/crm/inbox",
	"conexoes": "/crm/inbox?conexoes=1",
}


def _segredo() -> str:
	segredo = frappe.conf.get("janus_shared_secret") or ""
	return segredo if len(segredo) >= 32 else ""


def _so_janus() -> bool:
	"""O Janus esta configurado e ninguem liberou o login por senha para manutencao."""
	return bool(_segredo()) and not frappe.utils.cint(frappe.conf.get("janus_permitir_senha"))


def liberado_pelo_janus() -> bool:
	"""A pessoa atual e das que o Janus deixa entrar aqui: administracao ou grupo Financeiro.

	Exige o Janus ligado, o papel que so ele (ou um administrador) concede e a marca gravada na entrada.
	"""
	return (
		bool(_segredo())
		and PAPEIS_USUARIO[-1] in frappe.get_roles()
		and bool(frappe.defaults.get_user_default("janus_doc"))
	)


def _conferir(token: str, publico: str) -> dict:
	"""Confere a assinatura e a validade de um passe do Janus."""
	segredo = _segredo()
	if not segredo:
		frappe.throw(_("A entrada pelo Janus não está configurada neste site."), frappe.AuthenticationError)
	try:
		return jwt.decode(token, segredo, algorithms=["HS256"], audience=publico, issuer="janus")
	except jwt.PyJWTError:
		frappe.throw(_("Entrada inválida ou expirada. Abra o programa de novo pela tela inicial."), frappe.AuthenticationError)


def _documento(claims: dict) -> str:
	return "".join(c for c in str(claims.get("doc", "")) if c.isalnum())


def _usuario(claims: dict) -> str:
	"""Devolve o login (e-mail) do usuario, criando ou atualizando o cadastro.

	O login e o e-mail informado no Janus; sem e-mail, usa um endereco interno montado com o
	CPF/CNPJ, que nao recebe mensagens mas identifica a pessoa de forma estavel.
	"""
	doc = _documento(claims)
	nome = str(claims.get("name", "")).strip()
	if len(doc) not in (11, 14) or not nome:
		frappe.throw(_("Entrada inválida."), frappe.AuthenticationError)

	email = str(claims.get("email") or "").strip().lower() or f"{doc}@janus.local"
	admin = claims.get("role") == "ADMIN"
	papeis = list(PAPEIS_USUARIO) + ([PAPEL_ADMIN] if admin else [])

	if frappe.db.exists("User", email):
		user = frappe.get_doc("User", email)
		if not user.enabled:
			user.enabled = 1
	else:
		user = frappe.new_doc("User")
		user.email = email
		user.send_welcome_email = 0
		user.user_type = "System User"

	user.first_name = nome
	if claims.get("phone"):
		user.mobile_no = claims["phone"]
	user.flags.ignore_permissions = True
	user.flags.no_welcome_mail = True
	user.save(ignore_permissions=True)

	# Quem entra pelo Janus nunca digita senha aqui. Sem senha nenhuma, o programa mandaria a pessoa
	# para a tela de "definir senha" a cada entrada; por isso recebe uma senha aleatoria, que ninguem conhece.
	if not has_password(email):
		update_password(email, frappe.generate_hash(length=40))

	# O Janus manda no papel de administrador: quem deixa de administrar la perde aqui tambem.
	atuais = set(frappe.get_roles(email))
	frappe.flags.papeis_do_janus = True
	user.add_roles(*[p for p in papeis if p not in atuais])
	if not admin and PAPEL_ADMIN in atuais:
		user.remove_roles(PAPEL_ADMIN)
	# Liga o cadastro ao CPF/CNPJ, para o Janus achar as sessoes mesmo que o e-mail mude.
	frappe.defaults.set_user_default("janus_doc", doc, user=email)
	return email


def _guardar_nome(nome):
	"""Guarda o nome com que o hub se apresenta (o da instituicao), para o botao de voltar."""
	nome = str(nome or "").strip()[:120] or "Janus"
	# o proprio Frappe codifica o valor (os acentos chegam a tela como %xx, uma vez so)
	frappe.local.cookie_manager.set_cookie("janus_nome", nome, max_age=60 * 60 * 24 * 30)


def _guardar_volta(endereco):
	"""Guarda o endereco do Janus de onde a pessoa veio, para o botao "Voltar ao Janus"."""
	endereco = str(endereco or "")
	if endereco.startswith(("http://", "https://")):
		frappe.local.cookie_manager.set_cookie("janus_url", endereco, max_age=60 * 60 * 24 * 30)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def entrar(token: str = ""):
	"""Troca o passe do Janus por uma sessao. A seguranca e a assinatura do passe.

	E GET de proposito: o navegador chega aqui redirecionado pelo Janus, e um POST seria barrado
	pela protecao de CSRF sempre que ja houvesse uma sessao antiga aberta neste navegador.
	Como o passe passa pelo endereco, ele vale 60 segundos e so pode ser usado uma vez.
	"""
	claims = _conferir(token, "pandaproject")

	passe = "janus_passe:" + str(claims.get("jti"))
	if not claims.get("jti") or frappe.cache.get_value(passe):
		frappe.throw(_("Entrada inválida ou expirada. Abra o programa de novo pela tela inicial."), frappe.AuthenticationError)
	frappe.cache.set_value(passe, 1, expires_in_sec=300)

	email = _usuario(claims)
	frappe.flags.entrada_janus = True
	frappe.local.login_manager.login_as(email)
	_guardar_volta(claims.get("home"))
	_guardar_nome(claims.get("casa"))
	# Com um cookie antigo no navegador (sessao ja encerrada), o Frappe marca os cookies de sessao
	# para apagar no fim da resposta, o que levaria junto os novos.
	cookies = frappe.local.cookie_manager
	cookies.to_delete = [c for c in cookies.to_delete if c not in cookies.cookies]
	frappe.db.commit()

	frappe.local.response["type"] = "redirect"
	frappe.local.response["location"] = DESTINOS.get(str(claims.get("tela") or ""), "/crm")


def _origem_do_janus() -> str:
	"""Esquema e dominio do `janus_url` do site, ou vazio."""
	partes = urlparse(frappe.utils.cstr(frappe.conf.get("janus_url")))
	if partes.scheme not in ("http", "https") or not re.fullmatch(r"[A-Za-z0-9.\-\[\]:]+", partes.netloc):
		return ""
	return f"{partes.scheme}://{partes.netloc}"


def permitir_janela(response=None, request=None):
	"""Gancho after_request: so o Janus (e o proprio programa) pode mostrar a Moneta dentro de uma janela.

	Vale para os menus WhatsApp, Instagram e E-mail do Janus. Qualquer outro site que tente
	embutir a Moneta e barrado pelo navegador.
	"""
	if response is None or not _segredo():
		return
	origem = _origem_do_janus()
	atual = response.headers.get("Content-Security-Policy") or ""
	# paginas que ja definem quem pode embuti-las (formularios web) ficam como estao
	if not origem or "frame-ancestors" in atual:
		return
	regra = f"frame-ancestors 'self' {origem}"
	response.headers["Content-Security-Policy"] = f"{atual}; {regra}" if atual else regra
	response.headers.pop("X-Frame-Options", None)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def sair(token: str = ""):
	"""O Janus encerra as sessoes de uma pessoa: quando ela sai dele ou perde um acesso."""
	doc = _documento(_conferir(token, "pandaproject-sair"))
	if len(doc) not in (11, 14):
		frappe.throw(_("Entrada inválida."), frappe.AuthenticationError)
	logins = set(frappe.get_all("DefaultValue", {"defkey": "janus_doc", "defvalue": doc}, pluck="parent"))
	logins.add(f"{doc}@janus.local")
	for login in logins:
		if frappe.db.exists("User", login):
			sessoes = frappe.qb.DocType("Sessions")
			# anota antes de apagar: um pedido que ainda esteja em andamento regrava a sessao no cache
			for sid in frappe.qb.from_(sessoes).where(sessoes.user == login).select(sessoes.sid).run(pluck=True):
				frappe.cache.set_value(_encerrada(sid), 1, expires_in_sec=ENCERRADA_POR)
			clear_sessions(user=login, force=True)
	frappe.db.commit()
	return "ok"


def _encerrada(sid: str) -> str:
	return f"janus_encerrada:{sid}"


def recusar_encerrada():
	"""Gancho before_request: uma sessao que o Janus encerrou nao volta a valer.

	O Frappe, ao terminar um pedido que estava em andamento, grava a sessao de novo no cache, e ela
	passaria a valer outra vez. Aqui ela e apagada e o pedido segue como visitante.
	"""
	sid = frappe.session.sid
	if frappe.session.user == "Guest" or not frappe.cache.get_value(_encerrada(sid)):
		return
	delete_session(sid, reason="Encerrada pelo Janus")
	frappe.set_user("Guest")


def so_pelo_janus(login_manager=None):
	"""Gancho on_login: com o Janus ligado, nenhuma outra forma de entrar e aceita."""
	if not _so_janus() or frappe.flags.entrada_janus or login_manager.user == "Guest":
		return
	frappe.throw(_("Entre pela tela inicial do sistema."), frappe.AuthenticationError)


def mandar_ao_janus():
	"""Gancho before_request: quem nao esta com sessao nao ve tela de login, volta ao Janus."""
	pedido = frappe.local.request
	if pedido.method != "GET" or frappe.session.user != "Guest" or not _so_janus():
		return
	caminho = pedido.path.rstrip("/") or "/"
	if caminho != "/" and not any(caminho == t or caminho.startswith(t + "/") for t in TELAS):
		return
	for endereco in (pedido.cookies.get("janus_url"), frappe.conf.get("janus_url")):
		endereco = frappe.utils.cstr(endereco).strip('"')
		endereco = unquote(endereco)
		if endereco.startswith(("http://", "https://")):
			abort(redirect(endereco))
	abort(Response("Entre pela tela inicial para abrir a Moneta.", 401, content_type="text/plain; charset=utf-8"))


# ---------------------------------------------------------------- Google Drive e backup, comandados pelo Janus


@frappe.whitelist(allow_guest=True, methods=["POST"])
def configurar_drive(token: str = ""):
	"""Recebe do Janus a conta Google da instituicao: o mesmo Drive serve para todos os programas.

	O passe traz o cliente OAuth, a autorizacao (refresh token), o e-mail da conta e a pasta onde a
	Moneta deve criar a sua pasta ("Moneta"). Os segredos ficam criptografados nos documentos de
	configuracao, como quando a conexao e feita pela tela da Moneta.
	"""
	claims = _conferir(token, "pandaproject-drive")
	cid = str(claims.get("client_id") or "").strip()
	secret = str(claims.get("client_secret") or "").strip()
	refresh = str(claims.get("refresh_token") or "").strip()
	pai = str(claims.get("pai") or "").strip()
	if not (cid and secret and refresh and re.fullmatch(r"[A-Za-z0-9_-]{10,}", pai or "x" * 10)):
		frappe.throw(_("Dados do Drive incompletos."), frappe.ValidationError)

	google = frappe.get_single("Google Settings")
	google.enable = 1
	google.client_id = cid
	google.client_secret = secret
	google.save(ignore_permissions=True)

	cfg = frappe.get_single("Panda Integrations")
	cfg.drive_refresh_token = refresh
	cfg.drive_enabled = 1
	cfg.drive_account = str(claims.get("email") or "")[:140]
	cfg.drive_root_folder = str(claims.get("raiz") or "Moneta")[:140]
	cfg.save(ignore_permissions=True)
	frappe.db.set_global("panda_drive_pai", pai)
	frappe.db.commit()
	return {"ok": True}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def backup_drive(token: str = ""):
	"""Faz um backup completo da Moneta (banco e arquivos) e envia para a pasta do Drive indicada pelo Janus.

	Roda na hora (nao depende do agendador). Devolve os nomes dos arquivos enviados.
	A restauracao e feita no servidor com `bench restore` (ver deploy/restaurar-moneta.sh no Janus).
	"""
	import os

	import requests
	from frappe.utils.backups import new_backup

	from crm.panda import drive

	claims = _conferir(token, "pandaproject-backup")
	pasta = str(claims.get("pasta") or "")
	if not re.fullmatch(r"[A-Za-z0-9_-]{10,}", pasta):
		frappe.throw(_("Pasta do Drive inválida."), frappe.ValidationError)

	frappe.set_user("Administrator")
	feito = new_backup(ignore_files=False, force=True)
	arquivos = [
		feito.backup_path_db,
		getattr(feito, "backup_path_conf", None),
		getattr(feito, "backup_path_files", None),
		getattr(feito, "backup_path_private_files", None),
	]
	tok = drive._access_token()
	enviados = []
	for caminho in [a for a in arquivos if a]:
		local = frappe.get_site_path(caminho) if not os.path.isabs(caminho) else caminho
		if not os.path.exists(local):
			local = os.path.join(frappe.utils.get_bench_path(), "sites", caminho.lstrip("./"))
		if not os.path.exists(local):
			continue
		nome = os.path.basename(local)
		with open(local, "rb") as f:
			r = requests.post(
				f"{drive.UPLOAD}?uploadType=multipart&fields=id",
				headers={"Authorization": f"Bearer {tok}"},
				files={
					"metadata": ("metadata", frappe.as_json({"name": nome, "parents": [pasta]}), "application/json"),
					"file": (nome, f, "application/octet-stream"),
				},
				timeout=600,
			)
		r.raise_for_status()
		enviados.append(nome)
	return {"ok": True, "arquivos": enviados}
