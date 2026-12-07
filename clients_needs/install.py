# Copyright (c) 2026, SamiDev016 and contributors
# For license information, please see license.txt

"""Installation / migration helpers.

Frappe ships the Sales Invoice and Quotation "Classic" print formats as
builder layouts (``format_data``). There is no hook to append blocks to a
layout at print time, so this module creates a signed copy of each classic
layout with an extra HTML block that renders the verification QR code.

The copies are rebuilt on every migrate so they keep following the upstream
classic layout.
"""

from __future__ import annotations

import json

import frappe
from frappe import _

MODULE = "Clients needs"

# (doctype, classic print format, signed print format)
PRINT_FORMATS = (
	("Sales Invoice", "Sales Invoice Classic", "HW Facture de vente (signée)"),
	("Quotation", "Quotation Classic", "HW Devis (signé)"),
)

SIGNATURE_FIELDNAME = "_hw_signature_block"

# Options copied from the upstream classic format so the signed copy looks the same.
COPIED_OPTIONS = (
	"font",
	"font_size",
	"label_color",
	"value_color",
	"margin_top",
	"margin_bottom",
	"margin_left",
	"margin_right",
	"page_number",
	"absolute_value",
	"align_labels_right",
	"show_label_colon",
	"show_section_headings",
	"line_breaks",
	"css",
	"pdf_generator",
)


def after_install():
	ensure_signature_print_formats()


def after_migrate():
	ensure_signature_print_formats()


def ensure_signature_print_formats():
	"""Create/refresh the signed print formats and make them the defaults."""
	if "erpnext" not in frappe.get_installed_apps():
		return

	for doctype, source_name, target_name in PRINT_FORMATS:
		if not frappe.db.exists("Print Format", source_name):
			frappe.log_error(
				title="Signature: format source introuvable",
				message=f"Le format d'impression {source_name} est introuvable pour {doctype}.",
			)
			continue

		source = frappe.get_doc("Print Format", source_name)
		format_data = build_signed_format_data(source)

		if not format_data:
			continue

		save_signed_print_format(source, doctype, target_name, format_data)
		ensure_default_print_format(doctype, source_name, target_name)

	frappe.clear_cache()


def _is_signature_block(field: dict) -> bool:
	"""Return True for any field that renders the verification block.

	Older versions used a different fieldname, and a block may also have been
	added manually in the print format builder. Matching the helper itself
	guarantees that rebuilding the format never stacks duplicate blocks.
	"""
	return field.get("fieldname") == SIGNATURE_FIELDNAME or "hw_verification_block" in (
		field.get("html") or ""
	)


def build_signed_format_data(source) -> str | None:
	layout = frappe.parse_json(source.format_data) if source.format_data else None

	if not isinstance(layout, dict) or not layout.get("sections"):
		return None

	# The format is rebuilt on every migrate: never stack duplicate blocks.
	for section in layout["sections"]:
		for column in section.get("columns") or []:
			column["fields"] = [
				field
				for field in column.get("fields") or []
				if not _is_signature_block(field)
			]

	layout["sections"].append(
		{
			"label": "",
			"columns": [
				{
					"label": "",
					"fields": [
						{
							"label": "",
							"fieldname": SIGNATURE_FIELDNAME,
							"fieldtype": "HTML",
							"html": "{{ hw_verification_block(doc) }}",
							"custom": 1,
						}
					],
				}
			],
			"margin": {"top": 4, "right": 12, "bottom": 0, "left": 12},
		}
	)

	return json.dumps(layout, indent=1, ensure_ascii=False)


def save_signed_print_format(source, doctype: str, target_name: str, format_data: str):
	values = {
		"doc_type": doctype,
		"module": MODULE,
		"standard": "No",
		"custom_format": 0,
		"print_format_builder": 0,
		"print_format_builder_beta": 1,
		"print_format_type": "Jinja",
		"print_format_for": "DocType",
		"disabled": 0,
		"format_data": format_data,
	}

	for option in COPIED_OPTIONS:
		values[option] = source.get(option)

	if frappe.db.exists("Print Format", target_name):
		doc = frappe.get_doc("Print Format", target_name)
		if not doc.standard and all(doc.get(key) == value for key, value in values.items()):
			return

		doc.update(values)
		doc.flags.ignore_permissions = True
		doc.save(ignore_permissions=True)
		return

	doc = frappe.get_doc({"doctype": "Print Format", "name": target_name, **values})
	doc.flags.ignore_permissions = True
	doc.insert(ignore_permissions=True)


def ensure_default_print_format(doctype: str, source_name: str, target_name: str):
	existing = frappe.get_all(
		"Property Setter",
		filters={"doc_type": doctype, "property": "default_print_format"},
		fields=["name", "value"],
		limit=1,
	)

	current = existing[0].value if existing else None

	if current == target_name:
		return

	# Never override a default deliberately chosen by the site owner.
	if current and current != source_name:
		return

	values = {
		"doctype_or_field": "DocType",
		"doc_type": doctype,
		"property": "default_print_format",
		"value": target_name,
		"property_type": "Data",
		"is_system_generated": 1,
		"module": MODULE,
	}

	if existing:
		property_setter = frappe.get_doc("Property Setter", existing[0].name)
		property_setter.update(values)
	else:
		property_setter = frappe.get_doc({"doctype": "Property Setter", **values})

	property_setter.flags.ignore_permissions = True
	property_setter.save(ignore_permissions=True)
