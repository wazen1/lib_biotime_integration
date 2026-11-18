# Copyright (c) 2026, Lib and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class BioTimeIntegrationSettings(Document):
	def validate(self):
		from lib_biotime_integration.biotime import _validate_timezone

		self.timezone = _validate_timezone(self.timezone)

	def on_update(self):
		from lib_biotime_integration.biotime import ensure_site_timezone

		ensure_site_timezone(self)

	@frappe.whitelist()
	def sync_now(self):
		from lib_biotime_integration.biotime import sync_now

		return sync_now()
