// Copyright (c) 2026, SamiDev016 and contributors
// For license information, please see license.txt

frappe.provide("clients_needs.signature");

(function () {
	function add_signature_button(frm) {
		if (frm.is_new()) {
			return;
		}

		frm.add_custom_button(__("Authenticité (QR)"), () => open_signature_dialog(frm));
	}

	function open_signature_dialog(frm) {
		frappe.call({
			method: "clients_needs.signature.get_document_signature",
			args: {
				doctype: frm.doctype,
				name: frm.doc.name,
			},
			freeze: true,
			freeze_message: __("Préparation de la signature…"),
			callback(response) {
				const data = response.message;

				if (!data) {
					return;
				}

				const escape = frappe.utils.escape_html;
				const status_label = data.status === "Active" ? __("Active") : __("Révoquée");

				const dialog = frappe.msgprint({
					title: __("Vérification d'authenticité"),
					indicator: data.status === "Active" ? "green" : "orange",
					wide: true,
					message: `
						<div style="display:flex;gap:20px;align-items:flex-start;flex-wrap:wrap;">
							<div style="flex:0 0 auto;">
								<img src="${data.qr}" alt="${__("QR code de vérification")}"
									style="display:block;width:170px;height:170px;">
							</div>
							<div style="flex:1 1 280px;min-width:240px;">
								<p style="margin-top:0;">
									${__("Ce QR code permet de vérifier l'authenticité du document.")}
								</p>
								<p style="margin-bottom:6px;">
									<strong>${__("Statut")} :</strong> ${status_label}
								</p>
								<p style="margin-bottom:6px;word-break:break-all;">
									<strong>${__("Lien")} :</strong>
									<a href="${escape(data.verification_url)}" target="_blank"
										rel="noopener">${escape(data.verification_url)}</a>
								</p>
								<p style="margin-bottom:6px;word-break:break-all;">
									<strong>${__("Code")} :</strong>
									<span style="font-family:monospace;">${escape(data.verification_code)}</span>
								</p>
								<p style="margin-bottom:6px;">
									<strong>${__("Empreinte")} :</strong>
									<span style="font-family:monospace;">${escape(data.fingerprint)}…</span>
								</p>
								<p style="margin-bottom:6px;">
									<strong>${__("Signé le")} :</strong> ${escape(data.signed_on || "")}
								</p>
								${data.signer_full_name ? `
									${data.signer_image ? `
										<p style="margin-bottom:6px;">
											<img src="${escape(data.signer_image)}" alt="${__("Signature")}"
												style="max-width:160px;max-height:120px;display:block;">
										</p>
									` : ""}
									<p style="margin-bottom:6px;">
										<strong>${__("Signataire")} :</strong>
										${escape(data.signer_full_name)}${data.signer_designation ? " — " + escape(data.signer_designation) : ""}
									</p>
								` : ""}
								<p style="margin-bottom:0;">
									<strong>${__("Algorithme")} :</strong> ${escape(data.algorithm)}
								</p>
							</div>
						</div>
					`,
					primary_action: {
						label: __("Ouvrir le lien"),
						action() {
							window.open(data.verification_url, "_blank", "noopener");
						},
					},
					secondary_action: {
						label: __("Copier le lien"),
						action() {
							frappe.utils.copy_to_clipboard(
								data.verification_url,
								__("Lien copié dans le presse-papiers.")
							);
						},
					},
				});

				dialog.$wrapper.find("a[target='_blank']").attr("rel", "noopener noreferrer");
			},
		});
	}

	frappe.ui.form.on("Sales Invoice", {
		refresh: add_signature_button,
	});

	frappe.ui.form.on("Quotation", {
		refresh: add_signature_button,
	});

	frappe.ui.form.on("Travel Request", {
		refresh: add_signature_button,
	});
})();
