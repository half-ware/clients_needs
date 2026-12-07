// Copyright (c) 2026, SamiDev016 and contributors
// For license information, please see license.txt

frappe.ui.form.on("Profile Sign", {
	refresh(frm) {
		if (frm.doc.signature_image) {
			frm.get_field("signature_image").$wrapper.find("img").css({
				"max-height": "120px",
				"max-width": "260px",
				"object-fit": "contain",
			});
		}
	},
});
