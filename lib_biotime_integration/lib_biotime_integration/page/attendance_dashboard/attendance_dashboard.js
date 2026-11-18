frappe.pages["attendance-dashboard"] = frappe.pages["attendance-dashboard"] || {};

frappe.pages["attendance-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("لوحة الحضور والانصراف"),
		single_column: true,
	});
	page.main.html('<div id="lib-attendance-dashboard-root" aria-live="polite"></div>');
	const root = page.main[0].querySelector("#lib-attendance-dashboard-root");
	const render = () => window.libAttendanceDashboard?.render(root);
	render();
	setTimeout(render, 300);
};
