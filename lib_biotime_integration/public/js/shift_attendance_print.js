/* Adds an improved print layout to the standard Shift Attendance report.
 * It does not change HRMS data, report calculations, or the standard print action.
 */
(function () {
	const REPORT_NAME = "Shift Attendance";
	const MONTHLY_REPORT_NAME = "Monthly Attendance Sheet";
	const WEEKDAY_LABELS = {
		MON: "الإثنين",
		TUE: "الثلاثاء",
		WED: "الأربعاء",
		THU: "الخميس",
		FRI: "الجمعة",
		SAT: "السبت",
		SUN: "الأحد",
	};

	function escape_html(value) {
		return String(value ?? "—")
			.replace(/&/g, "&amp;")
			.replace(/</g, "&lt;")
			.replace(/>/g, "&gt;")
			.replace(/\"/g, "&quot;");
	}

	function status_label(row) {
		if (row.late_entry && row.status === "Present") return "حاضر متأخر";
		return {
			Present: "حاضر",
			Absent: "غائب",
			"On Leave": "إجازة",
			"Half Day": "نصف يوم",
			"Work From Home": "عمل عن بُعد",
		}[row.status] || row.status || "—";
	}

	function status_class(row) {
		if (row.late_entry && row.status === "Present") return "late";
		return {
			Present: "present",
			Absent: "absent",
			"On Leave": "leave",
			"Half Day": "half",
		}[row.status] || "";
	}

	function professional_print(report) {
		const rows = report.data || [];
		if (!rows.length) {
			frappe.msgprint("لا توجد بيانات ضمن الفترة المحددة للطباعة.");
			return;
		}
		const filters = report.get_filter_values();
		const body = rows
			.map(
				(row, index) => `<tr>
					<td>${index + 1}</td>
					<td>${escape_html(row.employee)}</td>
					<td>${escape_html(row.employee_name || row.employee)}</td>
					<td>${escape_html(row.attendance_date)}</td>
					<td>${escape_html(row.shift || "—")}</td>
					<td>${escape_html(row.in_time || "—")}</td>
					<td>${escape_html(row.out_time || "—")}</td>
					<td class="${status_class(row)}">${escape_html(status_label(row))}</td>
					<td>${escape_html(row.late_entry_hrs || "—")}</td>
					<td>${escape_html(row.early_exit_hrs || "—")}</td>
				</tr>`
			)
			.join("");
		const late_count = rows.filter((row) => row.late_entry).length;
		const leave_count = rows.filter((row) => row.status === "On Leave").length;
		const absent_count = rows.filter((row) => row.status === "Absent").length;
		const present_count = rows.filter((row) => row.status === "Present").length;
		const popup = window.open("", "_blank");
		if (!popup) {
			frappe.msgprint("يرجى السماح بالنوافذ المنبثقة لطباعة التقرير.");
			return;
		}
		popup.document.write(`<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><title>تقرير حضور المناوبات</title><style>
			@page{size:A4 landscape;margin:10mm}*{box-sizing:border-box}body{margin:0;padding:22px;background:#edf1f4;font-family:Tahoma,Arial,sans-serif;color:#17212b;font-size:11px}.page{max-width:1120px;min-height:180mm;margin:auto;background:#fff;padding:25px 28px 20px;box-shadow:0 8px 30px rgba(27,39,51,.12)}.header{display:grid;grid-template-columns:1fr 2fr 1fr;align-items:center;border-bottom:1px solid #d8c49d;padding-bottom:14px}.identity{display:flex;gap:9px;align-items:center;color:#573923;font-weight:700;font-size:15px}.mark{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;background:#5a3825;color:#f6d681;font-size:13px}.identity span,.sub,.document-meta{color:#7b8490;font-size:10px;font-weight:400}.title{text-align:center}.title h1{font-size:21px;margin:0 0 5px;color:#352317}.document-meta{text-align:left;line-height:1.8}.gold-line{height:4px;background:linear-gradient(90deg,#5a3825,#c89c45,#f4e4bd);margin:12px 0 16px}.filters{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-bottom:14px}.filter{padding:8px 9px;background:#faf6ee;border:1px solid #eee4d3;border-radius:4px}.filter b{display:block;color:#7d5b2f;font-size:10px;margin-bottom:3px}.summary{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:0 0 17px}.summary div{position:relative;overflow:hidden;background:#fff;border:1px solid #eee4d3;border-radius:5px;padding:10px 12px}.summary div:before{content:"";position:absolute;right:0;top:0;bottom:0;width:4px;background:#c89c45}.summary b{display:block;font-size:20px;color:#352317;margin-bottom:3px}.summary span{color:#7b8490;font-size:10px}table{width:100%;border-collapse:separate;border-spacing:0;border:1px solid #e2d4bc;border-radius:5px;overflow:hidden}th{background:#543721;color:#fff;padding:9px 6px;text-align:right;font-weight:700;font-size:10px}td{padding:9px 6px;border-bottom:1px solid #eee5d7;color:#25303b}tbody tr:nth-child(even){background:#fdfaf5}tbody tr:last-child td{border-bottom:0}.present{color:#1f7948!important;font-weight:700}.late{color:#b75c1a!important;font-weight:700}.leave{color:#1e6f9f!important;font-weight:700}.absent{color:#b42318!important;font-weight:700}.half{color:#71469c!important;font-weight:700}.footer{display:flex;justify-content:space-between;align-items:end;margin-top:22px;padding-top:12px;border-top:1px solid #d8c49d;color:#6c7580;font-size:10px}.signature{color:#3e2a1d;font-weight:700;min-width:220px;border-top:1px solid #6b5c51;text-align:center;padding-top:5px}@media print{body{padding:0;background:#fff}.page{max-width:none;min-height:0;padding:0;box-shadow:none}.filter{background:#faf6ee!important;-webkit-print-color-adjust:exact;print-color-adjust:exact}th,.mark,.summary div:before{print-color-adjust:exact;-webkit-print-color-adjust:exact}}</style></head><body><main class="page">
			<header class="header"><div class="identity"><div class="mark">Lib</div><div>${escape_html(filters.company || "الشركة")}<br><span>إدارة الموارد البشرية</span></div></div><div class="title"><h1>تقرير حضور المناوبات</h1><div class="sub">كشف تفصيلي للحضور والانصراف</div></div><div class="document-meta">تاريخ الطباعة: ${escape_html(frappe.datetime.get_today())}<br>عدد السجلات: ${rows.length}</div></header><div class="gold-line"></div>
			<section class="filters"><div class="filter"><b>من تاريخ</b>${escape_html(filters.from_date)}</div><div class="filter"><b>إلى تاريخ</b>${escape_html(filters.to_date)}</div><div class="filter"><b>الموظف</b>${escape_html(filters.employee || "جميع الموظفين")}</div><div class="filter"><b>الإدارة</b>${escape_html(filters.department || "جميع الإدارات")}</div><div class="filter"><b>المناوبة</b>${escape_html(filters.shift || "جميع المناوبات")}</div></section>
			<section class="summary"><div><b>${present_count}</b><span>سجلات الحضور</span></div><div><b>${late_count}</b><span>حالات التأخير</span></div><div><b>${leave_count}</b><span>سجلات الإجازات</span></div><div><b>${absent_count}</b><span>سجلات الغياب</span></div></section>
			<table><thead><tr><th>#</th><th>الرقم الوظيفي</th><th>الموظف</th><th>التاريخ</th><th>المناوبة</th><th>الدخول</th><th>الخروج</th><th>الحالة</th><th>مدة التأخير</th><th>الانصراف المبكر</th></tr></thead><tbody>${body}</tbody></table>
			<footer class="footer"><span>هذا التقرير مُستخرج من سجلات الحضور المعتمدة ضمن الفترة المحددة.</span><span class="signature">اعتماد إدارة الموارد البشرية</span></footer></main><script>window.onload=()=>window.print();<\/script></body></html>`);
		popup.document.close();
	}

	function attach_button(report) {
		if (!report || report.__lib_professional_print_added) return;
		report.__lib_professional_print_added = true;
		report.page.add_inner_button("طباعة احترافية", () => professional_print(report));
	}

	function install() {
		const config = frappe.query_reports && frappe.query_reports[REPORT_NAME];
		if (!config || config.__lib_professional_print_installed) return false;
		config.__lib_professional_print_installed = true;
		const original_onload = config.onload;
		config.onload = function (report) {
			original_onload && original_onload(report);
			attach_button(report);
		};
		if (frappe.query_report && frappe.query_report.report_name === REPORT_NAME) attach_button(frappe.query_report);
		return true;
	}

	function translate_monthly_day_headers() {
		const report = frappe.query_report;
		if (!report || report.report_name !== MONTHLY_REPORT_NAME) return;
		const root = report.$report && report.$report[0];
		if (!root) return;
		root.querySelectorAll(".dt-cell__content").forEach((cell) => {
			const text = cell.textContent.trim();
			const match = text.match(/^(MON|TUE|WED|THU|FRI|SAT|SUN)\s*(\d+)?$/i);
			if (!match) return;
			const label = WEEKDAY_LABELS[match[1].toUpperCase()];
			cell.textContent = match[2] ? `${label} ${match[2]}` : label;
		});
	}

	function install_monthly_translation() {
		const config = frappe.query_reports && frappe.query_reports[MONTHLY_REPORT_NAME];
		if (!config || config.__lib_monthly_arabic_installed) return false;
		config.__lib_monthly_arabic_installed = true;
		const original_after_render = config.after_datatable_render;
		config.after_datatable_render = function (datatable) {
			original_after_render && original_after_render(datatable);
			setTimeout(translate_monthly_day_headers, 0);
		};
		setTimeout(translate_monthly_day_headers, 0);
		return true;
	}

	function retry_install() {
		let tries = 0;
		const timer = setInterval(() => {
			install();
			install_monthly_translation();
			if (++tries > 30) clearInterval(timer);
		}, 200);
	}

	frappe.router.on("change", retry_install);
	retry_install();
})();
