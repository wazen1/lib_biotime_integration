"""Read-only data service for the Shift & Attendance landing dashboard."""

import frappe
from frappe.utils import add_days, getdate, today


ALLOWED_ROLES = {"System Manager", "HR Manager", "HR User"}


def _require_dashboard_access():
	roles = set(frappe.get_roles(frappe.session.user))
	if not frappe.has_permission("Attendance", "read") or not any(role in roles for role in ALLOWED_ROLES):
		frappe.throw("لا تملك صلاحية عرض لوحة الحضور والانصراف.", frappe.PermissionError)


def _count(filters):
	return frappe.db.count("Attendance", filters=filters)


@frappe.whitelist()
def get_attendance_dashboard_data(attendance_date=None, company=None):
	"""Return aggregates only; attendance records remain available through their normal permissions."""
	_require_dashboard_access()
	selected_date = getdate(attendance_date or today())
	company = company or frappe.defaults.get_user_default("Company") or "Lib"
	base = {"docstatus": 1, "company": company, "attendance_date": selected_date}

	present = _count({**base, "status": "Present"})
	absent = _count({**base, "status": "Absent"})
	late = _count({**base, "late_entry": 1})
	early_exit = _count({**base, "early_exit": 1})

	trend = []
	for offset in range(6, -1, -1):
		day = getdate(add_days(selected_date, -offset))
		day_base = {"docstatus": 1, "company": company, "attendance_date": day}
		trend.append(
			{
				"date": str(day),
				"present": _count({**day_base, "status": "Present"}),
				"late": _count({**day_base, "late_entry": 1}),
			}
		)

	shift_summary = frappe.get_all(
		"Attendance",
		filters={**base, "status": "Present"},
		fields=["shift", {"COUNT": "name", "as": "count"}],
		group_by="shift",
		order_by="count desc",
		limit_page_length=8,
	)
	late_records = frappe.get_all(
		"Attendance",
		filters={**base, "late_entry": 1},
		fields=["name", "employee", "employee_name", "shift"],
		order_by="employee_name asc",
		limit_page_length=4,
	)
	early_exit_records = frappe.get_all(
		"Attendance",
		filters={**base, "early_exit": 1},
		fields=["name", "employee", "employee_name", "shift"],
		order_by="employee_name asc",
		limit_page_length=4,
	)
	recent_checkins = frappe.get_all(
		"Employee Checkin",
		filters={"time": ("between", [f"{selected_date} 00:00:00", f"{selected_date} 23:59:59"])},
		fields=["name", "employee", "employee_name", "time", "log_type", "shift"],
		order_by="time desc",
		limit_page_length=10,
	)

	alerts = [
		{
			"kind": "late",
			"title": f"تأخر {entry.employee_name}",
			"text": f"المناوبة: {entry.shift or 'غير محددة'}",
			"name": entry.name,
		}
		for entry in late_records
	]
	alerts.extend(
		{
			"kind": "early",
			"title": f"انصراف مبكر: {entry.employee_name}",
			"text": f"المناوبة: {entry.shift or 'غير محددة'}",
			"name": entry.name,
		}
		for entry in early_exit_records
	)
	if not alerts:
		alerts.append(
			{
				"kind": "clear",
				"title": "لا توجد تنبيهات للحضور اليوم",
				"text": "لا توجد حالات تأخير أو انصراف مبكر مسجلة ضمن اليوم المحدد.",
				"name": "",
			}
		)

	return {
		"period": {"date": str(selected_date), "company": company},
		"metrics": {"present": present, "absent": absent, "late": late, "early_exit": early_exit},
		"trend": trend,
		"shift_summary": shift_summary,
		"alerts": alerts,
		"recent_checkins": recent_checkins,
	}
