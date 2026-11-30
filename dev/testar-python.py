"""Roda um modulo de teste no site de desenvolvimento sem ligar `allow_tests`, desfazendo tudo ao final.
Uso (no container): cd frappe-bench/sites && ../env/bin/python /workspace/testar-python.py crm.panda.tests.test_inbox
"""
import importlib
import sys
import unittest

import frappe

frappe.init(site="crm.localhost", sites_path=".")
frappe.connect()
frappe.flags.in_test = True
frappe.set_user("Administrator")
try:
	modulo = importlib.import_module(sys.argv[1])
	resultado = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(modulo))
finally:
	frappe.db.rollback()
	frappe.destroy()
sys.exit(0 if resultado.wasSuccessful() else 1)
