"""Initial, non-invasive setup for the BioTime integration application."""

import json

import frappe


MODULE = "Lib BioTime Integration"
SHIFT_ATTENDANCE_PRINT_FORMAT = "تقرير الحضور والانصراف - تصميم مصرفي"
LEGACY_SHIFT_ATTENDANCE_PRINT_FORMAT = "حضور المناوبات - تصميم مصرفي"
MONTHLY_ATTENDANCE_PRINT_FORMAT = "ورقة الحضور الشهرية - تصميم مصرفي"


# Site-level Arabic translations for the attendance reports.  Keeping these in
# the integration app avoids modifying HRMS source files and makes them safe to
# reapply after an HRMS update.
SHIFT_ATTENDANCE_TRANSLATIONS = {
	"Shift Attendance": "تقرير حضور المناوبات",
	"From Date": "من تاريخ",
	"To Date": "إلى تاريخ",
	"Employee": "الموظف",
	"Employee Name": "اسم الموظف",
	"Shift": "المناوبة",
	"Shift Type": "نوع المناوبة",
	"Department": "الإدارة",
	"Company": "الشركة",
	"Late Entry": "دخول متأخر",
	"Early Exit": "انصراف مبكر",
	"Consider Grace Period": "احتساب فترة السماح",
	"Include Shift Attendance Without Checkins": "تضمين حضور المناوبات دون سجل دخول أو خروج",
	"Include Company Descendants": "تضمين الشركات التابعة",
	"Present Records": "سجلات الحضور",
	"Half Day Records": "سجلات نصف يوم",
	"Absent Records": "سجلات الغياب",
	"Late Entries": "حالات التأخير",
	"Early Exits": "حالات الانصراف المبكر",
	"Attendance Date": "تاريخ الحضور",
	"Status": "الحالة",
	"Shift Start Time": "وقت بدء المناوبة",
	"Shift End Time": "وقت انتهاء المناوبة",
	"In Time": "وقت الدخول",
	"Out Time": "وقت الخروج",
	"Total Working Hours": "إجمالي ساعات العمل",
	"Late Entry By": "مدة التأخير",
	"Early Exit By": "مدة الانصراف المبكر",
	"Shift Actual Start Time": "وقت البدء الفعلي للمناوبة",
	"Shift Actual End Time": "وقت الانتهاء الفعلي للمناوبة",
	"Attendance ID": "رقم سجل الحضور",
	"Translate Data": "ترجمة البيانات",
	"Present": "حاضر",
	"Absent": "غائب",
	"Half Day": "نصف يوم",
	"Half Day/Other Half Present": "نصف يوم / النصف الآخر حضور",
	"Half Day/Other Half Absent": "نصف يوم / النصف الآخر غياب",
	"Work From Home": "عمل عن بُعد",
	"On Leave": "إجازة",
	"Holiday": "عطلة رسمية",
	"Weekly Off": "عطلة أسبوعية",
	"Mon": "الإثنين",
	"Tue": "الثلاثاء",
	"Wed": "الأربعاء",
	"Thu": "الخميس",
	"Fri": "الجمعة",
	"Sat": "السبت",
	"Sun": "الأحد",
}


def field(fieldname, label, fieldtype, **kwargs):
	return {"fieldname": fieldname, "label": label, "fieldtype": fieldtype, **kwargs}


def create_doctype(name, fields, *, issingle=False, autoname=None):
	if frappe.db.exists("DocType", name):
		return frappe.get_doc("DocType", name)
	doc = frappe.get_doc(
		{
			"doctype": "DocType",
			"name": name,
			"module": MODULE,
			"custom": 0,
			"issingle": issingle,
			"track_changes": 1,
			"autoname": autoname or "hash",
			"field_order": [item["fieldname"] for item in fields],
			"fields": fields,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc


def ensure_permission(doctype, role, **access):
	doc = frappe.get_doc("DocType", doctype)
	permission = next((row for row in doc.permissions if row.role == role and row.permlevel == 0), None)
	if not permission:
		permission = doc.append("permissions", {"role": role, "permlevel": 0})
	for key, value in access.items():
		setattr(permission, key, value)
	doc.save(ignore_permissions=True)


def apply_arabic_translations():
	"""Create or refresh the Arabic labels used by the Shift Attendance report."""
	for source_text, translated_text in SHIFT_ATTENDANCE_TRANSLATIONS.items():
		name = frappe.db.get_value(
			"Translation", {"language": "ar", "source_text": source_text, "context": ["in", ["", None]]}, "name"
		)
		if name:
			frappe.db.set_value("Translation", name, "translated_text", translated_text, update_modified=False)
		else:
			frappe.get_doc(
				{
					"doctype": "Translation",
					"language": "ar",
					"source_text": source_text,
					"translated_text": translated_text,
				}
			).insert(ignore_permissions=True)
	# Translation records are cached per language.
	frappe.cache.hdel("user_translations", "ar")
	frappe.cache.hdel("merged_translations", "ar")
	frappe.clear_cache()
	return {"translated": len(SHIFT_ATTENDANCE_TRANSLATIONS)}


def configure_shift_attendance_report_translation():
	"""Expose Frappe's data-translation switch on the standard Shift Attendance report."""
	if frappe.db.exists("Report", "Shift Attendance"):
		frappe.db.set_value("Report", "Shift Attendance", "add_translate_data", 1, update_modified=False)
		frappe.clear_cache(doctype="Report")
	return {"report": "Shift Attendance", "data_translation_enabled": True}


def create_shift_attendance_print_format():
	"""Register an improved native print format for the existing Shift Attendance report."""
	# Keep the same custom format while replacing its former name in the print dialog.
	if (
		frappe.db.exists("Print Format", LEGACY_SHIFT_ATTENDANCE_PRINT_FORMAT)
		and not frappe.db.exists("Print Format", SHIFT_ATTENDANCE_PRINT_FORMAT)
	):
		frappe.rename_doc(
			"Print Format",
			LEGACY_SHIFT_ATTENDANCE_PRINT_FORMAT,
			SHIFT_ATTENDANCE_PRINT_FORMAT,
			force=True,
		)
	html = """
<style>
  .bank-attendance-print { direction: rtl; font-family: Tahoma, Arial, sans-serif; color: #1f2933; font-size: 11px; }
  .bank-attendance-print .header { display: grid; grid-template-columns: 1fr 2fr 1fr; align-items: center; border-bottom: 1px solid #d8c49d; padding-bottom: 12px; }
  .bank-attendance-print .identity { color: #573923; font-weight: 700; font-size: 15px; }
  .bank-attendance-print .identity small, .bank-attendance-print .sub, .bank-attendance-print .meta { color: #7b8490; font-weight: 400; font-size: 10px; }
  .bank-attendance-print .title { text-align: center; }
  .bank-attendance-print h2 { margin: 0 0 5px; color: #352317; font-size: 21px; }
  .bank-attendance-print .meta { text-align: left; line-height: 1.8; }
  .bank-attendance-print .gold-line { height: 4px; background: #c89c45; margin: 12px 0 16px; }
  .bank-attendance-print .filters { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 14px; }
  .bank-attendance-print .filter { padding: 8px 9px; background: #faf6ee; border: 1px solid #eee4d3; border-radius: 4px; }
  .bank-attendance-print .filter b { display: block; color: #7d5b2f; font-size: 10px; margin-bottom: 3px; }
  .bank-attendance-print .summary { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 0 0 17px; }
  .bank-attendance-print .summary div { border: 1px solid #eee4d3; border-right: 4px solid #c89c45; border-radius: 5px; padding: 10px 12px; }
  .bank-attendance-print .summary b { display: block; color: #352317; font-size: 20px; margin-bottom: 3px; }
  .bank-attendance-print .summary span { color: #7b8490; font-size: 10px; }
  .bank-attendance-print table { width: 100%; border-collapse: separate; border-spacing: 0; border: 1px solid #e2d4bc; border-radius: 5px; overflow: hidden; }
  .bank-attendance-print th { background: #543721; color: #fff; padding: 9px 6px; text-align: right; font-size: 10px; }
  .bank-attendance-print td { padding: 9px 6px; border-bottom: 1px solid #eee5d7; color: #25303b; }
  .bank-attendance-print tbody tr:nth-child(even) { background: #fdfaf5; }
  .bank-attendance-print tbody tr:last-child td { border-bottom: 0; }
  .bank-attendance-print .present { color: #1f7948; font-weight: 700; }.bank-attendance-print .late { color: #b75c1a; font-weight: 700; }.bank-attendance-print .leave { color: #1e6f9f; font-weight: 700; }.bank-attendance-print .absent { color: #b42318; font-weight: 700; }
  .bank-attendance-print .footer { display: flex; justify-content: space-between; margin-top: 22px; padding-top: 12px; border-top: 1px solid #d8c49d; color: #6c7580; font-size: 10px; }
  .bank-attendance-print .signature { color: #3e2a1d; font-weight: 700; min-width: 220px; border-top: 1px solid #6b5c51; text-align: center; padding-top: 5px; }
  @media print { @page { size: A4 landscape; margin: 10mm; } thead { display: table-header-group; } tr { page-break-inside: avoid; } }
</style>
<div class="bank-attendance-print">
  {% var late_count = data.filter(row => row.late_entry).length; %}
  {% var leave_count = data.filter(row => row.status === "On Leave").length; %}
  {% var absent_count = data.filter(row => row.status === "Absent").length; %}
  {% var present_count = data.filter(row => row.status === "Present").length; %}
  <header class="header">
    <div class="identity">المصرف الإسلامي الليبي<br><small>إدارة الموارد البشرية</small></div>
    <div class="title"><h2>تقرير الحضور والانصراف</h2><div class="sub">كشف تفصيلي للحضور والانصراف</div></div>
    <div class="meta">تاريخ الطباعة: {%= frappe.datetime.get_today() %}<br>عدد السجلات: {%= data.length %}</div>
  </header>
  <div class="gold-line"></div>
  <section class="filters">
    <div class="filter"><b>من تاريخ</b>{%= filters.from_date || "—" %}</div><div class="filter"><b>إلى تاريخ</b>{%= filters.to_date || "—" %}</div><div class="filter"><b>الموظف</b>{%= filters.employee || "جميع الموظفين" %}</div><div class="filter"><b>الإدارة</b>{%= filters.department || "جميع الإدارات" %}</div><div class="filter"><b>المناوبة</b>{%= filters.shift || "جميع المناوبات" %}</div>
  </section>
  <section class="summary"><div><b>{%= present_count %}</b><span>سجلات الحضور</span></div><div><b>{%= late_count %}</b><span>حالات التأخير</span></div><div><b>{%= leave_count %}</b><span>سجلات الإجازات</span></div><div><b>{%= absent_count %}</b><span>سجلات الغياب</span></div></section>
  <table><thead><tr><th>#</th><th>الرقم الوظيفي</th><th>الموظف</th><th>التاريخ</th><th>المناوبة</th><th>الدخول</th><th>الخروج</th><th>الحالة</th><th>مدة التأخير</th><th>الانصراف المبكر</th></tr></thead><tbody>
  {% for(var i = 0; i < data.length; i++) { %}{% var row = data[i]; %}{% var status = row.late_entry && row.status === "Present" ? "حاضر متأخر" : ({"Present":"حاضر","Absent":"غائب","On Leave":"إجازة","Half Day":"نصف يوم"}[row.status] || row.status || "—"); %}{% var status_class = row.late_entry && row.status === "Present" ? "late" : ({"Present":"present","Absent":"absent","On Leave":"leave"}[row.status] || ""); %}
    <tr><td>{%= i + 1 %}</td><td>{%= row.employee || "—" %}</td><td>{%= row.employee_name || row.employee || "—" %}</td><td>{%= row.attendance_date || "—" %}</td><td>{%= row.shift || "—" %}</td><td>{%= row.in_time || "—" %}</td><td>{%= row.out_time || "—" %}</td><td class="{%= status_class %}">{%= status %}</td><td>{%= row.late_entry_hrs || "—" %}</td><td>{%= row.early_exit_hrs || "—" %}</td></tr>
  {% } %}
  </tbody></table>
  <footer class="footer"><span>هذا التقرير مُستخرج من سجلات الحضور المعتمدة ضمن الفترة المحددة.</span><span class="signature">اعتماد إدارة الموارد البشرية</span></footer>
</div>
"""
	values = {
		"doctype": "Print Format",
		"name": SHIFT_ATTENDANCE_PRINT_FORMAT,
		"print_format_for": "Report",
		"report": "Shift Attendance",
		"custom_format": 1,
		"print_format_type": "JS",
		"html": html,
		"css": "",
		"disabled": 0,
		"default_print_language": "ar",
	}
	if frappe.db.exists("Print Format", SHIFT_ATTENDANCE_PRINT_FORMAT):
		doc = frappe.get_doc("Print Format", SHIFT_ATTENDANCE_PRINT_FORMAT)
		doc.update(values)
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(values).insert(ignore_permissions=True)
	frappe.clear_cache(doctype="Print Format")
	return {"print_format": SHIFT_ATTENDANCE_PRINT_FORMAT}


def create_monthly_attendance_print_format():
	"""Register a bank-style native print format for Monthly Attendance Sheet."""
	html = """
<style>
  .bank-monthly-print { direction: rtl; font-family: Tahoma, Arial, sans-serif; color: #1f2933; font-size: 9px; }
  .bank-monthly-print .header { display: grid; grid-template-columns: 1fr 2fr 1fr; align-items: center; border-bottom: 1px solid #d8c49d; padding-bottom: 10px; }
  .bank-monthly-print .identity { color: #573923; font-weight: 700; font-size: 14px; }.bank-monthly-print small,.bank-monthly-print .meta,.bank-monthly-print .sub { color: #7b8490; font-weight: 400; font-size: 9px; }
  .bank-monthly-print .title { text-align:center; }.bank-monthly-print h2 { margin:0 0 4px; color:#352317; font-size:19px; }.bank-monthly-print .meta { text-align:left; line-height:1.8; }
  .bank-monthly-print .gold-line { height:4px; background:#c89c45; margin:10px 0 12px; }.bank-monthly-print .filters,.bank-monthly-print .summary { display:grid; gap:7px; }
  .bank-monthly-print .filters { grid-template-columns:repeat(5,1fr); margin-bottom:10px; }.bank-monthly-print .filter { padding:7px 8px; background:#faf6ee; border:1px solid #eee4d3; border-radius:4px; }.bank-monthly-print .filter b { display:block; color:#7d5b2f; font-size:9px; margin-bottom:2px; }
  .bank-monthly-print .summary { grid-template-columns:repeat(4,1fr); margin-bottom:13px; }.bank-monthly-print .summary div { border:1px solid #eee4d3; border-right:4px solid #c89c45; border-radius:4px; padding:7px 10px; }.bank-monthly-print .summary b { display:block; color:#352317; font-size:16px; }.bank-monthly-print .summary span { color:#7b8490; font-size:9px; }
  .bank-monthly-print table { width:100% !important; max-width:100% !important; table-layout:fixed; border-collapse:separate; border-spacing:0; border:1px solid #e2d4bc; border-radius:4px; overflow:hidden; }.bank-monthly-print th { background:#543721; color:#fff; padding:5px 1px; text-align:center; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:7px; }.bank-monthly-print th.day-header { padding:4px 0; overflow:visible; text-overflow:clip; font-size:10px; line-height:1; }.bank-monthly-print th.day-header span { display:block; font-weight:700; }.bank-monthly-print td { max-width:0; padding:5px 1px; border-bottom:1px solid #eee5d7; border-left:1px solid #f1eadf; text-align:center; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:7.5px; }.bank-monthly-print td:nth-child(n+5) { padding-right:0; padding-left:0; overflow:visible; text-overflow:clip; font-size:6.4px; letter-spacing:-0.25px; }.bank-monthly-print th:nth-child(1),.bank-monthly-print td:nth-child(1) { width:14px; }.bank-monthly-print th:nth-child(2),.bank-monthly-print td:nth-child(2) { width:30px; }.bank-monthly-print th:nth-child(3),.bank-monthly-print td:nth-child(3) { width:100px; }.bank-monthly-print th:nth-child(4),.bank-monthly-print td:nth-child(4) { width:90px; }.bank-monthly-print td.employee,.bank-monthly-print td.shift { text-align:right; font-weight:700; min-width:0; }.bank-monthly-print tbody tr:nth-child(even) { background:#fdfaf5; }.bank-monthly-print tbody tr:last-child td { border-bottom:0; }
  .bank-monthly-print .present { color:#1f7948; font-weight:700; }.bank-monthly-print .absent { color:#b42318; font-weight:700; }.bank-monthly-print .leave { color:#1e6f9f; font-weight:700; }.bank-monthly-print .holiday { color:#68717a; }.bank-monthly-print .half { color:#7751b5; font-weight:700; }
  .bank-monthly-print .footer { display:flex; justify-content:space-between; margin-top:16px; padding-top:9px; border-top:1px solid #d8c49d; color:#6c7580; font-size:9px; }.bank-monthly-print .signature { color:#3e2a1d; font-weight:700; min-width:190px; border-top:1px solid #6b5c51; text-align:center; padding-top:4px; }
  @media print { @page { size:A3 landscape; margin:8mm; } thead { display:table-header-group; } tr { page-break-inside:avoid; } }
</style>
<div class="bank-monthly-print">
  {% var rows = data.filter(row => row.employee); %}
  {% var day_columns = columns.filter(col => /^\\d{2}-\\d{2}-\\d{4}$/.test(col.fieldname)); %}
  {% var status_cells = rows.flatMap(row => day_columns.map(col => row[col.fieldname] || "")); %}
  {% var present_count = status_cells.filter(value => value === "حضور" || value === "منزلي").length; %}
  {% var leave_count = status_cells.filter(value => value === "إجازة").length; %}
  {% var absent_count = status_cells.filter(value => value === "غياب" || value === "نسف غياب").length; %}
  {% var status_class = function(value) { return (value === "حضور" || value === "منزلي") ? "present" : value === "غياب" ? "absent" : value === "إجازة" ? "leave" : (value || "").indexOf("نصف") >= 0 ? "half" : (value === "عطلة" || value === "راحة") ? "holiday" : ""; }; %}
  <header class="header"><div class="identity">المصرف الإسلامي الليبي<br><small>إدارة الموارد البشرية</small></div><div class="title"><h2>ورقة الحضور الشهرية</h2><div class="sub">سجل متابعة حضور الموظفين خلال الفترة المحددة</div></div><div class="meta">تاريخ الطباعة: {%= frappe.datetime.get_today() %}<br>عدد الموظفين: {%= rows.length %}</div></header>
  <div class="gold-line"></div>
  <section class="filters"><div class="filter"><b>أساس العرض</b>{%= filters.filter_based_on === "Month" ? "شهري" : "نطاق تاريخ" %}</div><div class="filter"><b>الشهر / السنة</b>{%= filters.month || "—" %} / {%= filters.year || "—" %}</div><div class="filter"><b>الموظف</b>{%= filters.employee || "جميع الموظفين" %}</div><div class="filter"><b>الإدارة</b>{%= filters.department || "جميع الإدارات" %}</div><div class="filter"><b>الفرع</b>{%= filters.branch || "جميع الفروع" %}</div></section>
  <section class="summary"><div><b>{%= rows.length %}</b><span>الموظفون في التقرير</span></div><div><b>{%= present_count %}</b><span>أيام الحضور</span></div><div><b>{%= leave_count %}</b><span>أيام الإجازات</span></div><div><b>{%= absent_count %}</b><span>أيام الغياب</span></div></section>
  <table><thead><tr><th>#</th><th>الرقم الوظيفي</th><th>الموظف</th><th>المناوبة</th>{% for(var d = 0; d < day_columns.length; d++) { %}<th class="day-header" title="{%= day_columns[d].fieldname %}"><span>{%= day_columns[d].fieldname.slice(0, 2) %}</span></th>{% } %}</tr></thead><tbody>
  {% for(var i = 0; i < rows.length; i++) { %}{% var row = rows[i]; %}<tr><td>{%= i + 1 %}</td><td>{%= row.employee || "—" %}</td><td class="employee">{%= row.employee_name || "—" %}</td><td class="shift">{%= row.shift || "—" %}</td>{% for(var d = 0; d < day_columns.length; d++) { %}{% var value = row[day_columns[d].fieldname] || "—"; %}<td class="{%= status_class(value) %}">{%= value %}</td>{% } %}</tr>{% } %}
  </tbody></table>
  <footer class="footer"><span>هذا التقرير مُستخرج من سجلات الحضور والإجازات المعتمدة ضمن الفترة المحددة.</span><span class="signature">اعتماد إدارة الموارد البشرية</span></footer>
</div>
"""
	values = {
		"doctype": "Print Format",
		"name": MONTHLY_ATTENDANCE_PRINT_FORMAT,
		"print_format_for": "Report",
		"report": "Monthly Attendance Sheet",
		"custom_format": 1,
		"print_format_type": "JS",
		"html": html,
		"css": "",
		"disabled": 0,
		"default_print_language": "ar",
	}
	if frappe.db.exists("Print Format", MONTHLY_ATTENDANCE_PRINT_FORMAT):
		doc = frappe.get_doc("Print Format", MONTHLY_ATTENDANCE_PRINT_FORMAT)
		doc.update(values)
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(values).insert(ignore_permissions=True)
	frappe.clear_cache(doctype="Print Format")
	return {"print_format": MONTHLY_ATTENDANCE_PRINT_FORMAT}


def create_workspace():
	if frappe.db.exists("Workspace", "ربط BioTime"):
		return
	shortcuts = [
		{"type": "DocType", "link_to": "BioTime Integration Settings", "label": "إعدادات BioTime"},
		{"type": "DocType", "link_to": "BioTime Employee Mapping", "label": "ربط موظفي BioTime"},
		{"type": "DocType", "link_to": "BioTime Raw Transaction", "label": "حركات BioTime"},
		{"type": "DocType", "link_to": "BioTime Sync Exception", "label": "استثناءات BioTime"},
		{"type": "DocType", "link_to": "BioTime Sync Run", "label": "سجل مزامنة BioTime"},
	]
	frappe.get_doc(
		{
			"doctype": "Workspace",
			"name": "ربط BioTime",
			"label": "ربط BioTime",
			"title": "ربط BioTime",
			"module": MODULE,
			"app": "lib_biotime_integration",
			"public": 1,
			"icon": "clock",
			"shortcuts": shortcuts,
			"content": json.dumps(
				[
					{"id": "settings", "type": "shortcut", "data": {"shortcut_name": "إعدادات BioTime", "col": 4}},
					{"id": "mapping", "type": "shortcut", "data": {"shortcut_name": "ربط موظفي BioTime", "col": 4}},
					{"id": "transactions", "type": "shortcut", "data": {"shortcut_name": "حركات BioTime", "col": 4}},
					{"id": "exceptions", "type": "shortcut", "data": {"shortcut_name": "استثناءات BioTime", "col": 4}},
					{"id": "runs", "type": "shortcut", "data": {"shortcut_name": "سجل مزامنة BioTime", "col": 4}},
				]
			),
		}
	).insert(ignore_permissions=True)


def add_attendance_sidebar_links():
	"""Place the integration in attendance navigation without changing HRMS files."""
	sidebar_name = "Shift & Attendance"
	if not frappe.db.exists("Workspace Sidebar", sidebar_name):
		return
	links = (
		("BioTime Integration Settings", "إعدادات BioTime"),
		("BioTime Device", "أجهزة BioTime"),
		("BioTime Employee Mapping", "ربط موظفي BioTime"),
		("BioTime Raw Transaction", "حركات BioTime"),
		("BioTime Sync Exception", "استثناءات BioTime"),
		("BioTime Sync Run", "مزامنة BioTime"),
	)
	for doctype, label in links:
		filters = {
			"parent": sidebar_name,
			"parenttype": "Workspace Sidebar",
			"link_type": "DocType",
			"link_to": doctype,
		}
		item_name = frappe.db.get_value("Workspace Sidebar Item", filters, "name")
		if item_name:
			frappe.db.set_value("Workspace Sidebar Item", item_name, "label", label, update_modified=False)
			continue
		frappe.get_doc(
			{
				"doctype": "Workspace Sidebar Item",
				"parent": sidebar_name,
				"parenttype": "Workspace Sidebar",
				"parentfield": "items",
				"type": "Link",
				"label": label,
				"link_type": "DocType",
				"link_to": doctype,
				"child": 0,
				"collapsible": 1,
				"keep_closed": 0,
				"show_arrow": 0,
				"indent": 0,
			}
		).insert(ignore_permissions=True)
	frappe.clear_cache()


def place_attendance_home_first():
	"""Keep the Home entry first in the Shift & Attendance navigation."""
	sidebar_name = "Shift & Attendance"
	items = frappe.get_all(
		"Workspace Sidebar Item",
		filters={"parent": sidebar_name, "parenttype": "Workspace Sidebar"},
		fields=["name", "label", "link_to", "idx"],
		order_by="idx, creation",
	)
	home_item = next(
		(item for item in items if item.label in {"الرئيسية", "Home"} or item.link_to == "Home"),
		None,
	)
	if not home_item:
		return {"moved": False, "reason": "Home item not found"}
	items.remove(home_item)
	items.insert(0, home_item)
	for index, item in enumerate(items, start=1):
		frappe.db.set_value("Workspace Sidebar Item", item.name, "idx", index, update_modified=False)
	frappe.clear_cache()
	return {"moved": True, "item": home_item.name}


def create_attendance_dashboard_page():
	"""Create the attendance landing page and redirect only the sidebar Home link to it."""
	page_name = "attendance-dashboard"
	if not frappe.db.exists("Page", page_name):
		frappe.get_doc(
			{
				"doctype": "Page",
				"page_name": page_name,
				"title": "لوحة الحضور والانصراف",
				"module": MODULE,
				"standard": "No",
			}
		).insert(ignore_permissions=True)

	sidebar_name = "Shift & Attendance"
	if frappe.db.exists("Workspace Sidebar", sidebar_name):
		home_item = frappe.db.get_value(
			"Workspace Sidebar Item",
			{
				"parent": sidebar_name,
				"parenttype": "Workspace Sidebar",
				"type": "Link",
				"idx": 1,
			},
			"name",
		)
		if home_item:
			frappe.db.set_value(
				"Workspace Sidebar Item",
				home_item,
				{"label": "الرئيسية", "link_type": "Page", "link_to": page_name},
				update_modified=False,
			)
	frappe.clear_cache(doctype="Page")
	frappe.clear_cache(doctype="Workspace")
	frappe.clear_cache(doctype="Workspace Sidebar")
	return {"page": page_name}


def create_attendance_dashboard_workspace():
	"""Render the dashboard inside the existing, otherwise empty attendance home workspace."""
	block_name = "لوحة الحضور والانصراف"
	block_values = {
		"html": '<div id="lib-attendance-dashboard-root" aria-live="polite"></div>',
		"script": """const attendanceDashboardRoot = root_element.querySelector('#lib-attendance-dashboard-root');
const renderAttendanceDashboard = () => window.libAttendanceDashboard && window.libAttendanceDashboard.render(attendanceDashboardRoot);
renderAttendanceDashboard();
setTimeout(renderAttendanceDashboard, 300);
""",
		"style": "#lib-attendance-dashboard-root { min-height: 240px; }",
	}
	if frappe.db.exists("Custom HTML Block", block_name):
		frappe.db.set_value("Custom HTML Block", block_name, block_values, update_modified=False)
	else:
		frappe.get_doc({"doctype": "Custom HTML Block", "name": block_name, **block_values}).insert(
			ignore_permissions=True
		)

	workspace_name = "Shift & Attendance"
	if frappe.db.exists("Workspace", workspace_name):
		workspace = frappe.get_doc("Workspace", workspace_name)
		workspace.label = workspace.label or "الحضور والمناوبات"
		if not any(row.custom_block_name == block_name for row in workspace.custom_blocks):
			workspace.append("custom_blocks", {"custom_block_name": block_name, "label": block_name})
		workspace.content = json.dumps(
			[
				{
					"id": "attendance-dashboard",
					"type": "custom_block",
					"data": {"custom_block_name": block_name, "col": 12},
				}
			]
		)
		workspace.save(ignore_permissions=True)

	if frappe.db.exists("Workspace Sidebar", workspace_name):
		home_item = frappe.db.get_value(
			"Workspace Sidebar Item",
			{"parent": workspace_name, "parenttype": "Workspace Sidebar", "type": "Link", "idx": 1},
			"name",
		)
		if home_item:
			frappe.db.set_value(
				"Workspace Sidebar Item",
				home_item,
				{"label": "الرئيسية", "link_type": "Workspace", "link_to": workspace_name},
				update_modified=False,
			)
	frappe.clear_cache(doctype="Workspace")
	frappe.clear_cache(doctype="Workspace Sidebar")
	return {"workspace": workspace_name, "block": block_name}


def execute():
	"""Create only integration-owned documents; no HRMS document is altered."""
	create_doctype(
		"BioTime Integration Settings",
		[
			field("section_connection", "اتصال BioTime", "Section Break"),
			field("enabled", "تفعيل المزامنة", "Check", default=0),
			field("company", "الشركة", "Link", options="Company", default="Lib", reqd=1),
			field("biotime_version", "إصدار BioTime", "Select", options="8.5\n9\nإصدار آخر"),
			field("sync_mode", "طريقة الربط", "Select", options="سحب عبر API\nاستيراد ملف آمن\nاستقبال من خدمة محلية", default="سحب عبر API", reqd=1),
			field("column_break_connection", "", "Column Break"),
			field("base_url", "رابط خادم BioTime", "Data"),
			field("api_username", "اسم مستخدم API", "Data"),
			field("api_password", "كلمة مرور API", "Password"),
			field("verify_ssl", "التحقق من شهادة الاتصال", "Check", default=1),
			field("section_sync", "إعدادات المزامنة", "Section Break"),
			field("timezone", "المنطقة الزمنية", "Data", default="Africa/Tripoli", reqd=1),
			field("sync_interval_minutes", "فترة المزامنة بالدقائق", "Int", default=5, reqd=1),
			field("initial_sync_from", "تاريخ بداية المزامنة الأولى", "Datetime"),
			field("allow_auto_checkin_creation", "السماح بإنشاء سجلات الدخول والخروج", "Check", default=0),
			field("section_status", "حالة الربط", "Section Break"),
			field("last_successful_sync", "آخر مزامنة ناجحة", "Datetime", read_only=1),
			field("last_sync_message", "آخر رسالة مزامنة", "Small Text", read_only=1),
		],
		issingle=True,
	)
	create_doctype(
		"BioTime Device",
		[
			field("device_name", "اسم الجهاز", "Data", reqd=1, in_list_view=1),
			field("device_id", "معرّف الجهاز في BioTime", "Data", reqd=1, in_list_view=1),
			field("branch", "الفرع", "Link", options="Branch"),
			field("shift_location", "موقع المناوبة", "Link", options="Shift Location"),
			field("ip_address", "عنوان الشبكة", "Data"),
			field("is_active", "نشط", "Check", default=1, in_list_view=1),
			field("notes", "ملاحظات", "Small Text"),
		],
	)
	create_doctype(
		"BioTime Employee Mapping",
		[
			field("employee", "الموظف", "Link", options="Employee", reqd=1, in_list_view=1),
			field("employee_name", "اسم الموظف", "Data", fetch_from="employee.employee_name", read_only=1),
			field("biotime_employee_id", "رقم الموظف في BioTime", "Data", reqd=1, in_list_view=1),
			field("biotime_badge_id", "رقم البطاقة أو البصمة", "Data", in_list_view=1),
			field("effective_from", "ساري من", "Date"),
			field("effective_to", "ساري إلى", "Date"),
			field("is_active", "نشط", "Check", default=1, in_list_view=1),
			field("notes", "ملاحظات", "Small Text"),
		],
	)
	create_doctype(
		"BioTime Sync Run",
		[
			field("naming_series", "سلسلة الترقيم", "Select", options="BIO-SYNC-.YYYY.-.####", default="BIO-SYNC-.YYYY.-.####", reqd=1),
			field("started_on", "وقت بدء المزامنة", "Datetime", reqd=1, in_list_view=1),
			field("finished_on", "وقت انتهاء المزامنة", "Datetime"),
			field("status", "الحالة", "Select", options="قيد التشغيل\nمكتملة\nمكتملة مع استثناءات\nفشلت", default="قيد التشغيل", in_list_view=1),
			field("sync_from", "من وقت", "Datetime"),
			field("sync_to", "إلى وقت", "Datetime"),
			field("received_count", "الحركات المستلمة", "Int", default=0),
			field("imported_count", "الحركات المستوردة", "Int", default=0),
			field("duplicate_count", "الحركات المكررة", "Int", default=0),
			field("exception_count", "الاستثناءات", "Int", default=0),
			field("error_summary", "ملخص الخطأ", "Small Text"),
		],
		autoname="naming_series:",
	)
	create_doctype(
		"BioTime Raw Transaction",
		[
			field("naming_series", "سلسلة الترقيم", "Select", options="BIO-TXN-.YYYY.-.#####", default="BIO-TXN-.YYYY.-.#####", reqd=1),
			field("sync_run", "عملية المزامنة", "Link", options="BioTime Sync Run", in_list_view=1),
			field("transaction_id", "رقم الحركة في BioTime", "Data", reqd=1, in_list_view=1),
			field("device", "جهاز BioTime", "Link", options="BioTime Device"),
			field("biotime_employee_id", "رقم الموظف في BioTime", "Data", reqd=1, in_list_view=1),
			field("punch_time", "وقت البصمة", "Datetime", reqd=1, in_list_view=1),
			field("raw_punch_type", "نوع الحركة الأصلي", "Data"),
			field("parsed_log_type", "نوع الحركة المعالج", "Select", options="\nIN\nOUT"),
			field("employee", "الموظف المطابق", "Link", options="Employee", read_only=1, in_list_view=1),
			field("employee_checkin", "سجل الدخول والخروج", "Link", options="Employee Checkin", read_only=1),
			field("processing_status", "حالة المعالجة", "Select", options="بانتظار المعالجة\nتمت المطابقة\nتم الاستيراد\nمكرر\nاستثناء\nتم التجاهل", default="بانتظار المعالجة", in_list_view=1),
			field("payload_hash", "بصمة بيانات الحركة", "Data", read_only=1),
			field("raw_payload", "البيانات الأصلية", "Code", options="JSON", read_only=1),
			field("error_message", "رسالة الخطأ", "Small Text", read_only=1),
		],
		autoname="naming_series:",
	)
	create_doctype(
		"BioTime Sync Exception",
		[
			field("naming_series", "سلسلة الترقيم", "Select", options="BIO-EXC-.YYYY.-.####", default="BIO-EXC-.YYYY.-.####", reqd=1),
			field("sync_run", "عملية المزامنة", "Link", options="BioTime Sync Run", in_list_view=1),
			field("raw_transaction", "حركة BioTime", "Link", options="BioTime Raw Transaction", in_list_view=1),
			field("exception_type", "نوع الاستثناء", "Select", options="موظف غير مربوط\nجهاز غير معروف\nحركة مكررة\nوقت غير صالح\nخطأ API\nخطأ آخر", reqd=1, in_list_view=1),
			field("employee", "الموظف", "Link", options="Employee"),
			field("details", "التفاصيل", "Small Text", reqd=1),
			field("status", "الحالة", "Select", options="مفتوح\nتحت المراجعة\nتمت المعالجة\nتم التجاهل", default="مفتوح", in_list_view=1),
			field("resolution_notes", "ملاحظات المعالجة", "Small Text"),
			field("resolved_by", "تمت المعالجة بواسطة", "Link", options="User", read_only=1),
			field("resolved_on", "وقت المعالجة", "Datetime", read_only=1),
		],
		autoname="naming_series:",
	)

	for doctype in (
		"BioTime Integration Settings",
		"BioTime Device",
		"BioTime Employee Mapping",
		"BioTime Sync Run",
		"BioTime Raw Transaction",
		"BioTime Sync Exception",
	):
		ensure_permission(doctype, "HR Manager", read=1, write=1, create=1, delete=1, print=1, export=1)
		ensure_permission(doctype, "System Manager", read=1, write=1, create=1, delete=1, print=1, export=1)
		ensure_permission(doctype, "HR User", read=1, write=1, create=1, print=1, export=1)

	create_workspace()
	add_attendance_sidebar_links()
	place_attendance_home_first()
	create_attendance_dashboard_page()
	create_attendance_dashboard_workspace()
	apply_arabic_translations()
	configure_shift_attendance_report_translation()
	create_shift_attendance_print_format()
	create_monthly_attendance_print_format()
	frappe.db.commit()
	return "Lib BioTime Integration setup completed"
