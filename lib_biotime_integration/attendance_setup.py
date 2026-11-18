"""Bank working-hours setup kept outside HRMS core."""

from __future__ import annotations

from datetime import date, timedelta

import frappe
from frappe.utils import getdate, now_datetime


SHIFT_NAME = "دوام المصرف 09:00 - 15:00"
HOLIDAY_LIST_NAME = "عطلات نهاية الأسبوع 2026"


def _ensure_weekend_holidays() -> str:
	"""Create the Friday/Saturday weekly-off list for the 2026 test calendar."""
	if frappe.db.exists("Holiday List", HOLIDAY_LIST_NAME):
		return HOLIDAY_LIST_NAME

	start = date(2026, 1, 1)
	end = date(2026, 12, 31)
	holidays = []
	current = start
	while current <= end:
		if current.weekday() in (4, 5):  # Friday and Saturday
			holidays.append(
				{
					"holiday_date": current.isoformat(),
					"description": "عطلة أسبوعية",
					"weekly_off": 1,
				}
			)
		current += timedelta(days=1)

	frappe.get_doc(
		{
			"doctype": "Holiday List",
			"holiday_list_name": HOLIDAY_LIST_NAME,
			"from_date": start.isoformat(),
			"to_date": end.isoformat(),
			"holidays": holidays,
		}
	).insert(ignore_permissions=True)
	return HOLIDAY_LIST_NAME


def _ensure_shift_type(holiday_list: str, start_date: str) -> str:
	values = {
		"start_time": "09:00:00",
		"end_time": "15:00:00",
		"holiday_list": holiday_list,
		"determine_check_in_and_check_out": "Strictly based on Log Type in Employee Checkin",
		"working_hours_calculation_based_on": "First Check-in and Last Check-out",
		"begin_check_in_before_shift_start_time": 60,
		# The official shift ends at 15:00; fingerprints remain valid until 22:00.
		"allow_check_out_after_shift_end_time": 420,
		"enable_late_entry_marking": 1,
		"late_entry_grace_period": 5,
		"enable_auto_attendance": 1,
		"process_attendance_after": start_date,
		"auto_update_last_sync": 1,
		"mark_auto_attendance_on_holidays": 0,
		"color": "Blue",
	}
	if frappe.db.exists("Shift Type", SHIFT_NAME):
		shift = frappe.get_doc("Shift Type", SHIFT_NAME)
		shift.update(values)
		shift.save(ignore_permissions=True)
	else:
		shift = frappe.get_doc({"doctype": "Shift Type", "name": SHIFT_NAME, **values})
		shift.insert(ignore_permissions=True)
	return shift.name


@frappe.whitelist()
def configure_employee_bank_shift(employee: str = "1204", start_date: str = "2026-09-08"):
	"""Assign Sunday–Thursday bank hours and reclassify imported logs for one employee."""
	frappe.only_for(("HR Manager", "System Manager"))
	if not frappe.db.exists("Employee", employee):
		frappe.throw("الموظف غير موجود.")

	start_date = str(getdate(start_date))
	holiday_list = _ensure_weekend_holidays()
	shift_type = _ensure_shift_type(holiday_list, start_date)
	assignment_name = frappe.db.exists(
		"Shift Assignment",
		{"employee": employee, "shift_type": shift_type, "start_date": start_date, "docstatus": 1},
	)
	if not assignment_name:
		assignment = frappe.get_doc(
			{
				"doctype": "Shift Assignment",
				"employee": employee,
				"shift_type": shift_type,
				"company": frappe.db.get_value("Employee", employee, "company"),
				"start_date": start_date,
				"status": "Active",
			}
		)
		assignment.insert(ignore_permissions=True)
		assignment.submit()
		assignment_name = assignment.name

	# Imported entries were created before the assignment, so HRMS classified them as off-shift.
	# Re-fetching their shift is safe and makes the eligible historical entry available to the report.
	updated = 0
	for name in frappe.get_all(
		"Employee Checkin",
		filters={"employee": employee, "time": [">=", start_date], "attendance": ["is", "not set"]},
		pluck="name",
	):
		checkin = frappe.get_doc("Employee Checkin", name)
		checkin.fetch_shift()
		checkin.flags.ignore_validate = True
		checkin.save(ignore_permissions=True)
		updated += 1

	shift = frappe.get_doc("Shift Type", shift_type)
	shift.db_set("last_sync_of_checkin", now_datetime(), update_modified=False)
	shift.process_auto_attendance(is_manually_triggered=True)
	frappe.db.commit()
	return {
		"shift_type": shift_type,
		"shift_assignment": assignment_name,
		"holiday_list": holiday_list,
		"checkins_reclassified": updated,
	}
