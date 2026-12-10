# Copyright (c) 2026, SamiDev016 and contributors
# For license information, please see license.txt
"""Signature numérique et vérification d'authenticité des documents.

Le principe :
- un code aléatoire (token) est généré pour chaque document ;
- une empreinte HMAC-SHA256 est calculée sur les données commerciales du document ;
- le QR code contient une URL publique ``/verification?code=<token>`` ;
- la page de vérification retrouve la signature, recalcule l'empreinte et
  indique si le document est authentique, modifié ou introuvable.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import mimetypes
import os
import re
import secrets
from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import cstr, flt, format_datetime, formatdate, fmt_money, get_url, getdate, now_datetime
from markupsafe import Markup, escape

SIGNATURE_DOCTYPE = "HW Document Signature"
PROFILE_SIGN_DOCTYPE = "Profile Sign"
SIGNED_DOCTYPES = ("Sales Invoice", "Quotation", "Travel Request")
DOCUMENT_TYPE_LABELS = {
	"Sales Invoice": "Facture de vente",
	"Quotation": "Devis",
	"Travel Request": "Demande de déplacement",
}
TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{20,64}$")
ALGORITHM = "HMAC-SHA256"

# Every user must have an active Profile Sign before validating a document.
REQUIRE_PROFILE_SIGN = True


# ---------------------------------------------------------------------------
# Signature
# ---------------------------------------------------------------------------


def _number(value, precision: int = 2) -> str:
	"""Format a number in a stable way, so the hash does not depend on float repr."""
	return f"{flt(value, precision):.{precision}f}"


def _party_name(doc) -> str:
	"""Stable customer identifier for both Sales Invoice and Quotation.

	Quotation stores the customer in ``party_name`` (it has no ``customer``
	column), whereas Sales Invoice uses ``customer``. The value must be the
	same whether the document comes from memory or from the database.
	"""
	return cstr(doc.get("customer") or doc.get("party_name"))


def _snapshot_customer(doc):
	"""Value for the Customer link of the signature record.

	Quotation can be addressed to a Lead or a Prospect, whose name is not a
	Customer and therefore cannot be stored in a Link to Customer.
	"""
	if doc.doctype == "Quotation":
		return doc.get("party_name") if doc.get("quotation_to") == "Customer" else None

	return doc.get("customer")


def _serialize(payload: dict) -> str:
	return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _travel_request_payload(doc) -> dict:
	itinerary = [
		{
			"travel_from": cstr(row.get("travel_from")),
			"travel_to": cstr(row.get("travel_to")),
			"mode_of_travel": cstr(row.get("mode_of_travel")),
			"meal_preference": cstr(row.get("meal_preference")),
			"departure_date": cstr(row.get("departure_date")),
			"arrival_date": cstr(row.get("arrival_date")),
			"travel_advance_required": 1 if row.get("travel_advance_required") else 0,
			"advance_amount": _number(row.get("advance_amount")),
			"lodging_required": 1 if row.get("lodging_required") else 0,
			"preferred_area_for_lodging": cstr(row.get("preferred_area_for_lodging")),
			"check_in_date": cstr(row.get("check_in_date")),
			"check_out_date": cstr(row.get("check_out_date")),
		}
		for row in doc.get("itinerary") or []
	]

	costings = [
		{
			"expense_type": cstr(row.get("expense_type")),
			"sponsored_amount": _number(row.get("sponsored_amount")),
			"funded_amount": _number(row.get("funded_amount")),
			"total_amount": _number(row.get("total_amount")),
		}
		for row in doc.get("costings") or []
	]

	return {
		"document_type": "Travel Request",
		"document_name": cstr(doc.get("name")),
		"company": cstr(doc.get("company")),
		"employee": cstr(doc.get("employee")),
		"employee_name": cstr(doc.get("employee_name")),
		"travel_type": cstr(doc.get("travel_type")),
		"travel_funding": cstr(doc.get("travel_funding")),
		"purpose_of_travel": cstr(doc.get("purpose_of_travel")),
		"description": cstr(doc.get("description")),
		"details_of_sponsor": cstr(doc.get("details_of_sponsor")),
		"other_details": cstr(doc.get("other_details")),
		"itinerary": itinerary,
		"costings": costings,
	}


def canonical_payload(doc) -> str:
	"""Build the canonical JSON payload that is signed for a document.

	Only commercial / identity / trip fields are included. Fields that
	legitimately change after signature (docstatus, outstanding amount, payment
	status, modified timestamp, etc.) are deliberately excluded.
	"""
	if doc.doctype == "Travel Request":
		return _serialize(_travel_request_payload(doc))

	items = []
	for row in doc.get("items") or []:
		items.append(
			{
				"item_code": cstr(row.get("item_code")),
				"item_name": cstr(row.get("item_name")),
				"description": cstr(row.get("description")),
				"qty": _number(row.get("qty"), 3),
				"uom": cstr(row.get("uom")),
				"rate": _number(row.get("rate")),
				"amount": _number(row.get("amount")),
				"discount_amount": _number(row.get("discount_amount")),
			}
		)

	taxes = []
	for row in doc.get("taxes") or []:
		taxes.append(
			{
				"description": cstr(row.get("description")),
				"charge_type": cstr(row.get("charge_type")),
				"account_head": cstr(row.get("account_head")),
				"rate": _number(row.get("rate"), 4),
				"tax_amount": _number(row.get("tax_amount")),
			}
		)

	payload = {
		"document_type": cstr(doc.get("doctype")),
		"document_name": cstr(doc.get("name")),
		"company": cstr(doc.get("company")),
		"party": _party_name(doc),
		"customer_name": cstr(doc.get("customer_name")),
		"currency": cstr(doc.get("currency")),
		"document_date": cstr(doc.get("posting_date") or doc.get("transaction_date")),
		"valid_till": cstr(doc.get("valid_till")),
		"net_total": _number(doc.get("net_total")),
		"total_taxes_and_charges": _number(doc.get("total_taxes_and_charges")),
		"grand_total": _number(doc.get("grand_total")),
		"items": items,
		"taxes": taxes,
	}

	return _serialize(payload)


def _get_secret() -> bytes:
	secret = frappe.conf.get("encryption_key")

	if not secret:
		frappe.throw(
			_(
				"La clé de chiffrement du site est introuvable. "
				"Elle est nécessaire pour signer les documents."
			)
		)

	return str(secret).encode("utf-8")


def compute_hash(payload: str) -> str:
	return hmac.new(_get_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def reference_key(doctype: str, name: str) -> str:
	return f"{doctype}::{name}"


def _document_party_name(doc):
	"""Name of the customer or employee shown on the verification page."""
	if doc.doctype == "Travel Request":
		return doc.get("employee_name") or doc.get("employee")

	return doc.get("customer_name")


def _document_total(doc):
	"""Amount shown on the verification page, if the doctype has one."""
	if doc.doctype == "Travel Request":
		return sum(flt(row.get("total_amount")) for row in doc.get("costings") or [])

	return flt(doc.get("grand_total"))


def _document_date(doc):
	value = doc.get("posting_date") or doc.get("transaction_date")
	if value:
		return value

	creation = doc.get("creation")
	return getdate(creation) if creation else None


def _snapshot_values(doc) -> dict:
	return {
		"company": doc.get("company"),
		"customer": _snapshot_customer(doc),
		"customer_name": _document_party_name(doc),
		"currency": doc.get("currency"),
		"document_date": _document_date(doc),
		"document_docstatus": doc.get("docstatus") or 0,
		"grand_total": _document_total(doc),
	}


def get_profile_sign(user=None):
	"""Return the active Profile Sign record of a user, if any."""
	user = user or frappe.session.user

	name = frappe.db.get_value(
		PROFILE_SIGN_DOCTYPE,
		{"user": user, "is_active": 1},
		"name",
	)

	return frappe.get_doc(PROFILE_SIGN_DOCTYPE, name) if name else None


def require_profile_sign(user=None):
	"""Return the active Profile Sign of ``user`` or stop the validation."""
	user = user or frappe.session.user
	profile = get_profile_sign(user)

	if not profile:
		frappe.throw(
			_(
				"Aucune signature active n'est définie pour l'utilisateur {0}. "
				"Créez une fiche « Profile Sign » avec une image de signature "
				"avant de valider des documents."
			).format(user)
		)

	if not profile.signature_image:
		frappe.throw(
			_(
				"La fiche « Profile Sign » de l'utilisateur {0} ne contient "
				"aucune image de signature."
			).format(user)
		)

	return profile


def signer_image_data_uri(file_url) -> str:
	"""Return a signature image as a data URI.

	The image is often uploaded as a private file, which the public verification
	page and the PDF renderer cannot load. Embedding the file contents makes the
	signature display independent from file permissions.
	"""
	file_url = cstr(file_url)
	if not file_url:
		return ""

	if file_url.startswith("data:"):
		return file_url

	if file_url.startswith("/private/files/"):
		root = frappe.get_site_path("private", "files")
		relative_path = file_url[len("/private/files/") :]
	elif file_url.startswith("/files/"):
		root = frappe.get_site_path("public", "files")
		relative_path = file_url[len("/files/") :]
	else:
		return ""

	root = os.path.realpath(root)
	path = os.path.realpath(os.path.join(root, relative_path))

	if not path.startswith(root + os.sep):
		return ""

	try:
		with open(path, "rb") as handle:
			content = handle.read()
	except OSError:
		return ""

	mime_type = mimetypes.guess_type(path)[0] or "image/png"
	return f"data:{mime_type};base64,{base64.b64encode(content).decode('ascii')}"


def signer_snapshot(doc, user=None) -> dict:
	"""Values of the validating user's signature, stored on the record.

	Only a validated (submitted) document carries a user signature. Drafts
	keep the fields empty.
	"""
	if (doc.get("docstatus") or 0) != 1:
		return {
			"profile_sign": None,
			"signer_full_name": None,
			"signer_designation": None,
			"signer_image": None,
		}

	user = user or doc.get("modified_by") or frappe.session.user
	profile = get_profile_sign(user)

	if profile:
		full_name = profile.full_name or profile.user
		designation = profile.designation
		image = profile.signature_image
	else:
		full_name = frappe.db.get_value("User", user, "full_name") or user
		designation = None
		image = None

	return {
		"profile_sign": profile.name if profile else None,
		"signer_full_name": full_name,
		"signer_designation": designation,
		"signer_image": image,
	}


def get_signature(doctype: str, name: str):
	"""Return the signature record for a document, if any."""
	sig_name = frappe.db.get_value(
		SIGNATURE_DOCTYPE,
		{"reference_key": reference_key(doctype, name)},
		"name",
	)

	if not sig_name:
		return None

	return frappe.get_doc(SIGNATURE_DOCTYPE, sig_name)


def _create_signature(doc, payload: str, signer_user=None):
	values = {
		"doctype": SIGNATURE_DOCTYPE,
		"reference_type": doc.doctype,
		"reference_name": doc.name,
		"reference_key": reference_key(doc.doctype, doc.name),
		"verification_code": secrets.token_urlsafe(32),
		"algorithm": ALGORITHM,
		"signature_hash": compute_hash(payload),
		"signed_data": payload,
		"signed_on": now_datetime(),
		"signed_by": frappe.session.user,
		"status": "Active",
		**_snapshot_values(doc),
		**signer_snapshot(doc, signer_user),
	}

	sig = frappe.get_doc(values)
	sig.flags.ignore_permissions = True

	try:
		sig.insert(ignore_permissions=True)
	except frappe.DuplicateEntryError:
		# Une impression simultanée a déjà créé la signature.
		existing = get_signature(doc.doctype, doc.name)
		if existing:
			return existing
		raise

	return sig


def _refresh_signature(sig, doc, payload: str, signer_user=None):
	"""Refresh a signature for a draft (or at submit time).

	The verification code is rotated so an old QR code printed from an older
	version of the draft cannot be reused.
	"""
	sig.verification_code = secrets.token_urlsafe(32)
	sig.signature_hash = compute_hash(payload)
	sig.signed_data = payload
	sig.signed_on = now_datetime()
	sig.signed_by = frappe.session.user
	sig.status = "Active"

	values = {**_snapshot_values(doc), **signer_snapshot(doc, signer_user)}

	for fieldname, value in values.items():
		sig.set(fieldname, value)

	sig.flags.ignore_permissions = True
	sig.save(ignore_permissions=True)
	return sig


def ensure_signature(doc, refresh: bool = False, force: bool = False, signer_user=None):
	"""Create the signature for ``doc`` if needed and return it.

	``refresh`` is used for drafts and when printing them. It must never be
	used when merely printing a submitted document: a submitted document whose
	data no longer matches its signature must stay detectable.

	``force`` always rotates the verification code. It is used at submit time,
	so a QR code printed from a draft cannot be confused with the final
	document.
	"""
	if not doc or doc.doctype not in SIGNED_DOCTYPES or not doc.get("name"):
		return None

	payload = canonical_payload(doc)
	sig = get_signature(doc.doctype, doc.name)

	if sig:
		if sig.status != "Active":
			# A revoked signature can only belong to a document that was
			# deleted. Frappe may reuse a document name afterwards, so the
			# record is revived for the new document instead of blocking it
			# (``reference_key`` is unique).
			return _refresh_signature(sig, doc, payload, signer_user)

		content_changed = not hmac.compare_digest(sig.signature_hash or "", compute_hash(payload))
		docstatus_changed = (sig.document_docstatus or 0) != (doc.docstatus or 0)

		if force or (refresh and (content_changed or docstatus_changed)):
			return _refresh_signature(sig, doc, payload, signer_user)

		return sig

	return _create_signature(doc, payload, signer_user)


def revoke_signature(doc):
	sig = get_signature(doc.doctype, doc.name)
	if sig and sig.status == "Active":
		frappe.db.set_value(
			SIGNATURE_DOCTYPE,
			sig.name,
			"status",
			"Revoked",
			update_modified=False,
		)


# ---------------------------------------------------------------------------
# Hooks
# ---------------------------------------------------------------------------


def on_submit(doc, method=None):
	user = frappe.session.user
	if REQUIRE_PROFILE_SIGN:
		require_profile_sign(user)

	ensure_signature(doc, refresh=True, force=True, signer_user=user)


def before_print(doc, method=None, print_settings=None):
	# A submitted document must not be re-signed on print, otherwise a modified
	# document would silently become "authentic" again.
	ensure_signature(doc, refresh=(doc.docstatus == 0))


def on_trash(doc, method=None):
	revoke_signature(doc)


# ---------------------------------------------------------------------------
# QR code / URL
# ---------------------------------------------------------------------------


def verification_url(code: str) -> str:
	return get_url(f"/verification?code={quote(code, safe='')}")


def generate_qr_svg_data_uri(data) -> str:
	"""Return a QR code as a base64 SVG data URI.

	Uses pyqrcode (already shipped with Frappe) so no extra dependency or
	Pillow is required.
	"""
	value = cstr(data)

	if not value:
		frappe.throw(_("Aucune donnée à encoder dans le QR code."))

	if len(value) > 2000:
		frappe.throw(_("La donnée du QR code est trop longue (max. 2000 caractères)."))

	import pyqrcode

	qr = pyqrcode.create(value, error="M")
	stream = io.BytesIO()
	qr.svg(stream, scale=5, quiet_zone=2)

	return "data:image/svg+xml;base64," + base64.b64encode(stream.getvalue()).decode("ascii")


def verification_block_html(doc) -> str:
	"""Jinja helper used by print formats to render the QR / signature block."""
	if not doc or doc.doctype not in SIGNED_DOCTYPES or not doc.get("name"):
		return ""

	sig = ensure_signature(doc, refresh=(doc.docstatus == 0))

	if not sig or sig.status != "Active":
		return ""

	url = verification_url(sig.verification_code)
	qr = generate_qr_svg_data_uri(url)
	code = escape(sig.verification_code)
	fingerprint = escape((sig.signature_hash or "")[:16].upper())
	url_display = escape(url)

	signer_name = escape(sig.get("signer_full_name") or "")
	signer_designation = escape(sig.get("signer_designation") or "")
	signer_image = escape(signer_image_data_uri(sig.get("signer_image")))

	if signer_name:
		image_html = (
			f'<img src="{signer_image}" alt="Signature de l\'utilisateur" '
			'style="display: inline-block; max-width: 200px; max-height: 120px; margin-bottom: 4px;">'
			if signer_image
			else ""
		)
		designation_html = (
			f'<div style="font-size: 11px; color: #4b5563;">{signer_designation}</div>'
			if signer_designation
			else ""
		)
		signature_header = f"""
			<div style="text-align: center; margin-bottom: 12px;">
				{image_html}
				<div style="font-size: 11px; font-weight: 700; color: #111827;">{signer_name}</div>
				{designation_html}
			</div>
		"""
	else:
		unsigned_label = (
			"Signature utilisateur non disponible"
			if (doc.docstatus or 0) == 1
			else "Document non validé — aucune signature utilisateur"
		)
		signature_header = f"""
			<div style="text-align: center; margin-bottom: 10px; font-size: 9px; color: #9ca3af;">
				{unsigned_label}
			</div>
		"""

	html = f"""
	<div class="hw-doc-signature" style="margin-top: 16px; padding-top: 10px; border-top: 1px solid #d1d5db; page-break-inside: avoid; font-family: Arial, Helvetica, sans-serif;">
		{signature_header}
		<table style="width: 100%; border-collapse: collapse;">
			<tr>
				<td style="min-width: 100px; vertical-align: middle; padding-right: 10px;">
					<img src="{qr}" alt="QR code de vérification" style="display: block; width: 88px; height: 88px;">
				</td>
				<td style="vertical-align: middle; font-size: 9px; line-height: 1.4; color: #374151;">
					<div style="font-size: 9px; font-weight: 700; color: #111827; margin-bottom: 2px;">
						DOCUMENT SIGNÉ NUMÉRIQUEMENT
					</div>
					<div>Scannez ce QR code pour vérifier l'authenticité de ce document.</div>
					<div style="margin-top: 3px; word-break: break-all;">
						<span style="color: #6b7280;">Lien :</span>
						<a href="{url_display}" style="color: #1d4ed8; text-decoration: none;">{url_display}</a>
					</div>
					<div>
						<span style="color: #6b7280;">Code :</span>
						<span style="font-family: monospace;">{code}</span>
					</div>
					<div>
						<span style="color: #6b7280;">Empreinte :</span>
						<span style="font-family: monospace;">{fingerprint}</span>
					</div>
				</td>
			</tr>
		</table>
	</div>
	"""

	return Markup(html)


# ---------------------------------------------------------------------------
# Public verification
# ---------------------------------------------------------------------------


def _document_type_label(doctype: str) -> str:
	return _(DOCUMENT_TYPE_LABELS.get(doctype, doctype))


def _document_display_labels(doctype: str):
	if doctype == "Travel Request":
		return _("Employé"), _("Total estimé")

	return _("Client"), _("Total TTC")


def _base_result(sig) -> dict:
	currency = sig.currency
	total = flt(sig.grand_total)
	party_label, total_label = _document_display_labels(sig.reference_type)

	return {
		"status": "invalid",
		"document_type": sig.reference_type,
		"document_type_label": _document_type_label(sig.reference_type),
		"document_name": sig.reference_name,
		"company": sig.company or "",
		"customer_name": sig.customer_name or sig.customer or "",
		"party_label": party_label,
		"currency": currency or "",
		"grand_total": total,
		"total_label": total_label,
		"show_total": total != 0 or sig.reference_type != "Travel Request",
		"grand_total_display": fmt_money(total, currency=currency) if currency else fmt_money(total),
		"document_date": cstr(sig.document_date),
		"document_date_display": formatdate(sig.document_date, "dd/MM/yyyy") if sig.document_date else "",
		"signed_on": cstr(sig.signed_on),
		"signed_on_display": format_datetime(sig.signed_on, "dd/MM/yyyy HH:mm") if sig.signed_on else "",
		"signed_by": sig.signed_by or "",
		"signer_full_name": sig.get("signer_full_name") or "",
		"signer_designation": sig.get("signer_designation") or "",
		"signer_image": signer_image_data_uri(sig.get("signer_image")),
		"fingerprint": (sig.signature_hash or "")[:16].upper(),
		"algorithm": sig.algorithm or ALGORITHM,
		"document_docstatus": sig.document_docstatus,
		"document_status": {
			0: _("Brouillon"),
			1: _("Validé"),
			2: _("Annulé"),
		}.get(sig.document_docstatus, ""),
		"is_draft": False,
		"is_cancelled": False,
	}


def verify_code(code: str) -> dict:
	"""Verify a verification code and return sanitized information for the page."""
	code = cstr(code).strip()

	if not code:
		return {"status": "no_code"}

	if not TOKEN_PATTERN.match(code):
		return {"status": "invalid"}

	sig_name = frappe.db.get_value(
		SIGNATURE_DOCTYPE,
		{"verification_code": code},
		"name",
	)

	if not sig_name:
		return {"status": "invalid"}

	sig = frappe.get_doc(SIGNATURE_DOCTYPE, sig_name)

	if sig.reference_type not in SIGNED_DOCTYPES:
		return {"status": "invalid"}

	result = _base_result(sig)

	if sig.status != "Active":
		result["status"] = "revoked"
		return result

	try:
		doc = frappe.get_doc(sig.reference_type, sig.reference_name)
	except (frappe.DoesNotExistError, frappe.ValidationError):
		result["status"] = "missing"
		return result

	docstatus = doc.docstatus or 0
	result["document_docstatus"] = docstatus
	result["document_status"] = {
		0: _("Brouillon"),
		1: _("Validé"),
		2: _("Annulé"),
	}.get(docstatus, "")
	result["is_draft"] = docstatus == 0
	result["is_cancelled"] = docstatus == 2

	current_hash = compute_hash(canonical_payload(doc))
	result["status"] = (
		"valid" if hmac.compare_digest(current_hash, sig.signature_hash or "") else "modified"
	)

	return result


# ---------------------------------------------------------------------------
# Desk API
# ---------------------------------------------------------------------------


@frappe.whitelist()
def get_document_signature(doctype: str, name: str) -> dict:
	"""Return (and lazily create) the signature of a document for the Desk UI."""
	if doctype not in SIGNED_DOCTYPES:
		frappe.throw(_("Ce type de document n'est pas signé."))

	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")

	sig = ensure_signature(doc, refresh=(doc.docstatus == 0))

	if not sig:
		frappe.throw(_("Impossible de signer ce document."))

	url = verification_url(sig.verification_code)

	return {
		"verification_code": sig.verification_code,
		"verification_url": url,
		"qr": generate_qr_svg_data_uri(url),
		"signature_hash": sig.signature_hash,
		"fingerprint": (sig.signature_hash or "")[:16].upper(),
		"algorithm": sig.algorithm or ALGORITHM,
		"signed_on": format_datetime(sig.signed_on, "dd/MM/yyyy HH:mm") if sig.signed_on else "",
		"signed_by": sig.signed_by or "",
		"signer_full_name": sig.get("signer_full_name") or "",
		"signer_designation": sig.get("signer_designation") or "",
		"signer_image": sig.get("signer_image") or "",
		"status": sig.status,
	}
