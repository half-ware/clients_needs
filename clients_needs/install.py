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

# (doctype, source print format, signed print format)
# A source is required for builder layouts shipped by an app. ``None`` means
# the signed format is built from the layout defined in this module.
PRINT_FORMATS = (
	("Sales Invoice", "Sales Invoice Classic", "HW Facture de vente (signée)"),
	("Quotation", "Quotation Classic", "HW Devis (signé)"),
	("Travel Request", None, "HW Demande de déplacement (signée)"),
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

# Layout of the signed Travel Request format. The verification block itself is
# appended by ``finalize_layout``, like for the other doctypes.
TRAVEL_REQUEST_HTML = """
{%- set company_currency = frappe.db.get_value("Company", doc.company, "default_currency") -%}
<div style="font-family: Arial, Helvetica, sans-serif; color: #111827; font-size: 11px; line-height: 1.45;">
	<table style="width: 100%; border-collapse: collapse;">
		<tr>
			<td style="vertical-align: top;">
				<div style="font-size: 17px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em;">
					{{ _("Travel Request") }}
				</div>
				<div style="color: #6b7280; margin-top: 2px;">{{ doc.name }}</div>
			</td>
			<td style="width: 210px; vertical-align: top; text-align: right;">
				<div style="font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Date") }}</div>
				<div style="font-weight: 700;">{{ frappe.utils.formatdate(doc.creation, "dd/MM/yyyy") }}</div>
				<div style="margin-top: 7px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Company") }}</div>
				<div>{{ frappe.db.get_value("Company", doc.company, "company_name") or doc.company or "" }}</div>
			</td>
		</tr>
	</table>

	<hr style="border: none; border-top: 2px solid #111827; margin: 10px 0 14px;">

	<table style="width: 100%; border-collapse: collapse; margin-bottom: 14px;">
		<tr>
			<td style="width: 50%; vertical-align: top; padding-right: 16px;">
				<div style="font-size: 9px; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: .04em; margin-bottom: 5px;">
					{{ _("Employee") }}
				</div>
				<table style="width: 100%; border-collapse: collapse;">
					<tr>
						<td style="width: 42%; color: #6b7280; padding: 2px 0;">{{ _("Name") }}</td>
						<td style="padding: 2px 0; font-weight: 700;">{{ doc.employee_name or doc.employee }}</td>
					</tr>
					<tr>
						<td style="color: #6b7280; padding: 2px 0;">{{ _("Employee ID") }}</td>
						<td style="padding: 2px 0;">{{ doc.employee }}</td>
					</tr>
					{% if doc.prefered_email %}
					<tr>
						<td style="color: #6b7280; padding: 2px 0;">{{ _("Email") }}</td>
						<td style="padding: 2px 0;">{{ doc.prefered_email }}</td>
					</tr>
					{% endif %}
					{% if doc.cell_number %}
					<tr>
						<td style="color: #6b7280; padding: 2px 0;">{{ _("Cell Number") }}</td>
						<td style="padding: 2px 0;">{{ doc.cell_number }}</td>
					</tr>
					{% endif %}
				</table>
			</td>
			<td style="width: 50%; vertical-align: top; padding-left: 16px; border-left: 1px solid #e5e7eb;">
				<div style="font-size: 9px; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: .04em; margin-bottom: 5px;">
					{{ _("Trip") }}
				</div>
				<table style="width: 100%; border-collapse: collapse;">
					<tr>
						<td style="width: 42%; color: #6b7280; padding: 2px 0;">{{ _("Travel Type") }}</td>
						<td style="padding: 2px 0; font-weight: 700;">{{ _(doc.travel_type) if doc.travel_type else "" }}</td>
					</tr>
					<tr>
						<td style="color: #6b7280; padding: 2px 0;">{{ _("Travel Funding") }}</td>
						<td style="padding: 2px 0;">{{ _(doc.travel_funding) if doc.travel_funding else "" }}</td>
					</tr>
					<tr>
						<td style="color: #6b7280; padding: 2px 0;">{{ _("Purpose of Travel") }}</td>
						<td style="padding: 2px 0;">{{ _(doc.purpose_of_travel) if doc.purpose_of_travel else "" }}</td>
					</tr>
					{% if doc.name_of_organizer %}
					<tr>
						<td style="color: #6b7280; padding: 2px 0;">{{ _("Name of Organizer") }}</td>
						<td style="padding: 2px 0;">{{ doc.name_of_organizer }}</td>
					</tr>
					{% endif %}
					{% if doc.address_of_organizer %}
					<tr>
						<td style="color: #6b7280; padding: 2px 0;">{{ _("Address of Organizer") }}</td>
						<td style="padding: 2px 0;">{{ doc.address_of_organizer }}</td>
					</tr>
					{% endif %}
				</table>
			</td>
		</tr>
	</table>

	{% if doc.description %}
	<div style="margin-bottom: 14px;">
		<div style="font-size: 9px; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: .04em; margin-bottom: 3px;">
			{{ _("Description") }}
		</div>
		<div style="border: 1px solid #e5e7eb; border-radius: 4px; padding: 7px 9px;">{{ doc.description }}</div>
	</div>
	{% endif %}

	{% if doc.itinerary %}
	<div style="font-size: 9px; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: .04em; margin-bottom: 4px;">
		{{ _("Itinerary") }}
	</div>
	<table style="width: 100%; border-collapse: collapse; margin-bottom: 14px;">
		<thead>
			<tr style="border-bottom: 1px solid #9ca3af;">
				<th style="text-align: left; padding: 4px 4px 4px 0; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("From") }}</th>
				<th style="text-align: left; padding: 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("To") }}</th>
				<th style="text-align: left; padding: 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Mode") }}</th>
				<th style="text-align: left; padding: 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Departure") }}</th>
				<th style="text-align: left; padding: 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Arrival") }}</th>
				<th style="text-align: right; padding: 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Advance") }}</th>
				<th style="text-align: left; padding: 4px 0 4px 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Lodging") }}</th>
			</tr>
		</thead>
		<tbody>
			{% for row in doc.itinerary %}
			<tr style="border-bottom: 1px solid #e5e7eb;">
				<td style="padding: 5px 4px 5px 0;">{{ row.travel_from }}</td>
				<td style="padding: 5px 4px;">{{ row.travel_to }}</td>
				<td style="padding: 5px 4px;">{{ _(row.mode_of_travel) if row.mode_of_travel else "" }}</td>
				<td style="padding: 5px 4px; white-space: nowrap;">
					{% if row.departure_date %}{{ frappe.utils.format_datetime(row.departure_date, "dd/MM/yyyy HH:mm") }}{% endif %}
				</td>
				<td style="padding: 5px 4px; white-space: nowrap;">
					{% if row.arrival_date %}{{ frappe.utils.format_datetime(row.arrival_date, "dd/MM/yyyy HH:mm") }}{% endif %}
				</td>
				<td style="padding: 5px 4px; text-align: right; white-space: nowrap;">
					{% if row.travel_advance_required %}{{ row.advance_amount or "" }}{% endif %}
				</td>
				<td style="padding: 5px 0 5px 4px;">
					{% if row.lodging_required %}
						{{ _("Yes") }}{% if row.preferred_area_for_lodging %} — {{ row.preferred_area_for_lodging }}{% endif %}
						{% if row.check_in_date %}<br>{{ frappe.utils.formatdate(row.check_in_date, "dd/MM/yyyy") }}{% endif %}
						{% if row.check_out_date %} → {{ frappe.utils.formatdate(row.check_out_date, "dd/MM/yyyy") }}{% endif %}
					{% else %}
						{{ _("No") }}
					{% endif %}
				</td>
			</tr>
			{% endfor %}
		</tbody>
	</table>
	{% endif %}

	{% if doc.costings %}
	<div style="font-size: 9px; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: .04em; margin-bottom: 4px;">
		{{ _("Costing") }}
	</div>
	<table style="width: 100%; border-collapse: collapse; margin-bottom: 14px;">
		<thead>
			<tr style="border-bottom: 1px solid #9ca3af;">
				<th style="text-align: left; padding: 4px 4px 4px 0; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Expense Type") }}</th>
				<th style="text-align: right; padding: 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Sponsored Amount") }}</th>
				<th style="text-align: right; padding: 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Funded Amount") }}</th>
				<th style="text-align: right; padding: 4px 0 4px 4px; font-size: 9px; color: #6b7280; text-transform: uppercase;">{{ _("Total") }}</th>
			</tr>
		</thead>
		<tbody>
			{% for row in doc.costings %}
			<tr style="border-bottom: 1px solid #e5e7eb;">
				<td style="padding: 5px 4px 5px 0;">{{ row.expense_type }}</td>
				<td style="padding: 5px 4px; text-align: right; white-space: nowrap;">{{ frappe.utils.fmt_money(row.sponsored_amount or 0, currency=company_currency) }}</td>
				<td style="padding: 5px 4px; text-align: right; white-space: nowrap;">{{ frappe.utils.fmt_money(row.funded_amount or 0, currency=company_currency) }}</td>
				<td style="padding: 5px 0 5px 4px; text-align: right; white-space: nowrap; font-weight: 700;">{{ frappe.utils.fmt_money(row.total_amount or 0, currency=company_currency) }}</td>
			</tr>
			{% endfor %}
			<tr>
				<td colspan="3" style="padding: 6px 4px 0 0; text-align: right; font-weight: 700;">{{ _("Total") }}</td>
				<td style="padding: 6px 0 0 4px; text-align: right; font-weight: 700; white-space: nowrap;">
					{{ frappe.utils.fmt_money(doc.costings | map(attribute="total_amount") | map("float") | sum, currency=company_currency) }}
				</td>
			</tr>
		</tbody>
	</table>
	{% endif %}

	{% if doc.other_details %}
	<div style="margin-bottom: 6px;">
		<div style="font-size: 9px; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: .04em; margin-bottom: 3px;">
			{{ _("Other Details") }}
		</div>
		<div style="border: 1px solid #e5e7eb; border-radius: 4px; padding: 7px 9px;">{{ doc.other_details }}</div>
	</div>
	{% endif %}
</div>
"""

# Layouts that do not come from a builder print format shipped by another app.
HTML_LAYOUTS = {
	"Travel Request": TRAVEL_REQUEST_HTML,
}


def after_install():
	ensure_signature_print_formats()


def after_migrate():
	ensure_signature_print_formats()


def ensure_signature_print_formats():
	"""Create/refresh the signed print formats and make them the defaults."""
	if "erpnext" not in frappe.get_installed_apps():
		return

	for doctype, source_name, target_name in PRINT_FORMATS:
		source = None
		if source_name:
			if not frappe.db.exists("Print Format", source_name):
				frappe.log_error(
					title="Signature: format source introuvable",
					message=f"Le format d'impression {source_name} est introuvable pour {doctype}.",
				)
				continue

			source = frappe.get_doc("Print Format", source_name)
			format_data = build_signed_format_data(source)
		else:
			format_data = build_html_format_data(doctype)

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

	return finalize_layout(layout)


def build_html_format_data(doctype: str) -> str | None:
	"""Build a signed format for a doctype whose layout lives in this module."""
	html = HTML_LAYOUTS.get(doctype)

	if not html:
		return None

	layout = {
		"sections": [
			{
				"label": "",
				"columns": [
					{
						"label": "",
						"fields": [
							{
								"label": "",
								"fieldname": "_hw_document_body",
								"fieldtype": "HTML",
								"html": html,
								"custom": 1,
							}
						],
					}
				],
				"margin": {"top": 0, "right": 0, "bottom": 0, "left": 0},
			}
		]
	}

	return finalize_layout(layout)


def finalize_layout(layout: dict) -> str:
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

	if source:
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
