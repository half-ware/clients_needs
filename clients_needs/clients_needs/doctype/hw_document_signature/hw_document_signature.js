// Copyright (c) 2026, SamiDev016 and contributors
// For license information, please see license.txt

frappe.ui.form.on("HW Document Signature", {
	refresh(frm) {
		if (!frm.doc.verification_code) {
			return;
		}

		const url =
			window.location.origin +
			"/verification?code=" +
			encodeURIComponent(frm.doc.verification_code);

		frm.add_custom_button(__("Ouvrir la vérification"), () => {
			window.open(url, "_blank");
		});
	},
});
