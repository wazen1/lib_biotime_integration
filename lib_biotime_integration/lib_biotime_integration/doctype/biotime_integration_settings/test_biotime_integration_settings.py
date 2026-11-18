# Copyright (c) 2026, Lib and Contributors
# See license.txt

from datetime import datetime

import frappe
from frappe.tests import IntegrationTestCase

from lib_biotime_integration.biotime import _punch_time


# On IntegrationTestCase, the doctype test records and all
# link-field test record dependencies are recursively loaded
# Use these module variables to add/remove to/from that list
EXTRA_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]
IGNORE_TEST_RECORD_DEPENDENCIES = ["Company"]



class IntegrationTestBioTimeIntegrationSettings(IntegrationTestCase):
	"""
	Integration tests for BioTimeIntegrationSettings.
	Use this class for testing interactions between multiple components.
	"""

	def test_aware_punch_time_is_converted_to_configured_timezone(self):
		self.assertEqual(
			_punch_time("2026-10-04T06:25:15+00:00", "Africa/Tripoli"),
			datetime(2026, 10, 4, 8, 25, 15),
		)

	def test_naive_biotime_value_remains_local_wall_clock_time(self):
		self.assertEqual(
			_punch_time("2026-10-04 08:25:15", "Africa/Tripoli"),
			datetime(2026, 10, 4, 8, 25, 15),
		)

	def test_saving_settings_aligns_system_timezone(self):
		frappe.db.set_single_value("System Settings", "time_zone", "Asia/Kolkata")
		frappe.db.set_value("User", "Administrator", "time_zone", "Asia/Kolkata", update_modified=False)
		settings = frappe.get_single("BioTime Integration Settings")
		settings.timezone = "Africa/Tripoli"
		settings.save(ignore_permissions=True)
		self.assertEqual(
			frappe.db.get_single_value("System Settings", "time_zone"),
			"Africa/Tripoli",
		)
		self.assertEqual(frappe.db.get_value("User", "Administrator", "time_zone"), "Africa/Tripoli")
