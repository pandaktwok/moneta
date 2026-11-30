"""Quem ve as contas de e-mail. Rodar no Docker:
docker compose exec frappe bash -c "cd frappe-bench && bench --site crm.localhost run-tests --module crm.panda.tests.test_inbox"

As contas e mensagens sao gravadas direto no banco (sem falar com servidor de e-mail) e desfeitas ao final.
"""
from pathlib import Path

import frappe
from frappe.tests.utils import FrappeTestCase

from crm.panda import inbox

CONTA = "ZZ Teste Compartilhada"


def _pessoa(email: str, do_janus: bool) -> str:
	user = frappe.get_doc(
		{"doctype": "User", "email": email, "first_name": "Teste", "send_welcome_email": 0, "user_type": "System User"}
	)
	user.flags.no_welcome_mail = True
	user.insert(ignore_permissions=True)
	frappe.flags.papeis_do_janus = True
	user.add_roles("Sales User", "Sales Manager")
	if do_janus:
		frappe.defaults.set_user_default("janus_doc", "52998224725", user=email)
	return email


class TestContasDeEmail(FrappeTestCase):
	def setUp(self):
		self.config = dict(frappe.local.conf)
		frappe.local.conf["janus_shared_secret"] = "segredo-de-teste-com-mais-de-32-caracteres"
		self.financeiro = _pessoa("zz.financeiro@exemplo.org", do_janus=True)
		self.outra = _pessoa("zz.sem.janus@exemplo.org", do_janus=False)
		frappe.get_doc(
			{
				"doctype": "Email Account",
				"name": CONTA,
				"email_account_name": CONTA,
				"email_id": "zz.compartilhada@exemplo.org",
				"enable_incoming": 1,
				"enable_outgoing": 1,
			}
		).db_insert()
		msg = frappe.get_doc(
			{
				"doctype": "Communication",
				"name": "zz-teste-mensagem",
				"communication_type": "Communication",
				"communication_medium": "Email",
				"sent_or_received": "Received",
				"subject": "Mensagem de teste",
				"content": "Oi",
				"sender": "alguem@exemplo.org",
				"email_account": CONTA,
				"communication_date": frappe.utils.now_datetime(),
				"email_status": "Open",
			}
		)
		msg.db_insert()
		self.mensagem = msg.name
		self.disco = Path(frappe.get_site_path("private", "files", "zz-teste-anexo.txt"))
		self.disco.write_bytes(b"conteudo do anexo")
		for nome, onde in (("zz-teste-anexo", msg.name), ("zz-teste-solto", None)):
			frappe.get_doc(
				{
					"doctype": "File",
					"name": nome,
					"file_name": "Relatório.txt",
					"file_url": "/private/files/zz-teste-anexo.txt",
					"is_private": 1,
					"attached_to_doctype": "Communication" if onde else None,
					"attached_to_name": onde,
				}
			).db_insert()

	def tearDown(self):
		self.disco.unlink(missing_ok=True)
		frappe.set_user("Administrator")
		frappe.local.conf.clear()
		frappe.local.conf.update(self.config)
		frappe.db.rollback()

	def _contas(self):
		return [c.name for c in inbox.get_accounts()["accounts"]]

	def test_financeiro_vindo_do_janus_ve_le_e_responde_todas(self):
		frappe.set_user(self.financeiro)
		self.assertIn(CONTA, self._contas())
		self.assertIn(CONTA, [c.name for c in inbox.get_accounts()["can_send"]])
		self.assertIn(self.mensagem, [m["name"] for m in inbox.get_messages(account=CONTA)])
		aberta = inbox.get_message(self.mensagem)
		self.assertEqual(aberta["subject"], "Mensagem de teste")
		self.assertEqual([a.file_url for a in aberta["attachments"]], ["/api/method/crm.panda.inbox.anexo?name=zz-teste-anexo"])
		resposta = inbox.anexo("zz-teste-anexo")
		self.assertEqual(resposta.get_data(), b"conteudo do anexo")
		self.assertEqual(resposta.headers["Content-Disposition"], "attachment; filename*=UTF-8''Relat%C3%B3rio.txt")
		# so anexos de mensagens passam por aqui
		self.assertRaises(frappe.PermissionError, inbox.anexo, "zz-teste-solto")

	def test_quem_nao_veio_do_janus_so_ve_as_ligadas_a_si(self):
		frappe.set_user(self.outra)
		self.assertNotIn(CONTA, self._contas())
		self.assertRaises(frappe.PermissionError, inbox.get_messages, account=CONTA)
		self.assertRaises(frappe.PermissionError, inbox.get_message, self.mensagem)
		self.assertRaises(frappe.PermissionError, inbox.anexo, "zz-teste-anexo")

	def test_sem_o_janus_vale_a_regra_antiga(self):
		frappe.local.conf["janus_shared_secret"] = ""
		frappe.set_user(self.financeiro)
		self.assertNotIn(CONTA, self._contas())
