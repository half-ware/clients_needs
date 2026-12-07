# Copyright (c) 2026, SamiDev016 and contributors
# For license information, please see license.txt

"""Jinja methods exposed to print formats.

Only this wrapper is exported, keeping the internal signature helpers out of
the Jinja global namespace.
"""

from clients_needs.signature import verification_block_html


def hw_verification_block(doc) -> str:
	"""Return the HTML block (QR code + verification URL) for a signed document."""
	return verification_block_html(doc)
