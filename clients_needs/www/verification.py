# Copyright (c) 2026, SamiDev016 and contributors
# For license information, please see license.txt

"""Public page used by the QR code printed on signed documents."""

import frappe
from frappe import _

from clients_needs.signature import verify_code

no_cache = 1


def get_context(context):
	code = frappe.form_dict.get("code") or ""

	context.no_cache = 1
	context.code = code
	context.result = verify_code(code)
	context.title = _("Vérification d'authenticité")
	context.metatags = {
		"description": _("Vérifiez l'authenticité d'une facture ou d'un devis."),
		"robots": "noindex, nofollow",
	}

	return context
