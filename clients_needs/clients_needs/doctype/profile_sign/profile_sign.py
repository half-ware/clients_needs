# Copyright (c) 2026, SamiDev016 and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class ProfileSign(Document):
	def validate(self):
		self.validate_user()
		self.set_full_name()
		self.validate_image()

	def validate_user(self):
		if not self.user:
			frappe.throw(_("Veuillez sélectionner un utilisateur."))

		if not frappe.db.exists("User", self.user):
			frappe.throw(_("L'utilisateur {0} n'existe pas.").format(self.user))

	def set_full_name(self):
		if not self.full_name:
			self.full_name = frappe.db.get_value("User", self.user, "full_name") or self.user

	def validate_image(self):
		if self.is_active and not self.signature_image:
			frappe.throw(
				_(
					"Une signature active doit contenir une image de signature. "
					"Téléversez une image ou désactivez la signature."
				)
			)

	def on_trash(self):
		if frappe.db.exists("HW Document Signature", {"profile_sign": self.name}):
			frappe.throw(
				_(
					"Cette signature est utilisée par des documents déjà signés. "
					"Désactivez-la au lieu de la supprimer."
				)
			)
