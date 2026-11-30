"""O PandaProject e so em portugues: nao existe opcao de outro idioma."""
import frappe

IDIOMA = "pt-BR"
# Formatos brasileiros. Só preenchem o que estiver vazio.
PADROES = {"currency": "BRL", "number_format": "#.###,##", "date_format": "dd/mm/yyyy"}


def forcar_na_requisicao():
	"""Vale para a tela inteira, qualquer que seja o idioma do navegador."""
	frappe.local.lang = IDIOMA


def forcar_no_usuario(doc, method=None):
	doc.language = IDIOMA


def aplicar_a_todos():
	"""Acerta o sistema e os usuarios que ja existem (roda a cada migracao)."""
	frappe.db.set_single_value("System Settings", "language", IDIOMA)
	frappe.db.sql(
		"update `tabUser` set language=%s where name != 'Guest' and ifnull(language, '') != %s",
		(IDIOMA, IDIOMA),
	)
	for chave, valor in PADROES.items():
		atual = frappe.db.get_single_value("System Settings", chave)
		if not atual:
			frappe.db.set_single_value("System Settings", chave, valor)
		# a tela le estes valores dos padroes do sistema, que nascem em formato americano
		if frappe.db.get_default(chave) != (atual or valor):
			frappe.db.set_default(chave, atual or valor)
