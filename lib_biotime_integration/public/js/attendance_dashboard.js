(() => {
	const COLORS = ["#6B3920", "#C9902A", "#2D7D53", "#8B4E2A", "#C0392B", "#7C5C46"];
	const fmt = (v) => new Intl.NumberFormat("ar-LY").format(Number(v || 0));
	const esc = (v) =>
		String(v || "")
			.replaceAll("&", "&amp;")
			.replaceAll("<", "&lt;")
			.replaceAll(">", "&gt;")
			.replaceAll('"', "&quot;")
			.replaceAll("'", "&#039;");
	const dateLabel = (v) =>
		new Intl.DateTimeFormat("ar-LY", { weekday: "long", year: "numeric", month: "long", day: "numeric" }).format(
			new Date(`${v}T00:00:00`)
		);
	const shiftDate = (v, days) => {
		const d = new Date(`${v}T00:00:00`);
		d.setDate(d.getDate() + days);
		return d.toISOString().slice(0, 10);
	};

	/* ──────────────────────────────────────── STYLES ── */
	function installStyle(root) {
		const host = root && root.getRootNode ? root.getRootNode() : document;
		if (host.querySelector && host.querySelector("#lib-att-style")) return;
		const s = document.createElement("style");
		s.id = "lib-att-style";
		s.textContent = `
:root{--att-green:#2d7d53;--att-amber:#c9902a;--att-red:#c0392b;--att-blue:#8b4e2a;--att-card:#ffffff;--att-border:#e8dfd2;--att-text:#2c1810;--att-muted:#7c5c46;--att-shadow:0 3px 12px rgba(71,45,25,0.055);--att-shadow-lg:0 8px 22px rgba(71,45,25,0.11);--att-br:#6b3920;--att-gold:#c9902a}
.att-wrap{--att-green:#2d7d53;--att-amber:#c9902a;--att-red:#c0392b;--att-card:#ffffff;--att-border:#e8dfd2;--att-text:#2c1810;--att-muted:#7c5c46;--att-shadow:0 3px 12px rgba(71,45,25,0.055);--att-shadow-lg:0 8px 22px rgba(71,45,25,0.11);--att-br:#6b3920;--att-gold:#c9902a;direction:rtl;font-family:"Cairo","Inter",system-ui,sans-serif;padding:20px;margin:4px 0 30px;color:var(--att-text);background:linear-gradient(135deg,#faf9f7 0%,#f4f5f6 100%);border:1px solid #e6e2dc;border-radius:18px;box-shadow:0 10px 28px rgba(71,45,25,0.06)}
/* ── header ── */
.att-header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;padding:18px 22px;background:linear-gradient(135deg,#fff 0%,#fffaf2 100%);border:1px solid var(--att-border);border-right:4px solid var(--att-gold);border-radius:13px;margin-bottom:14px;box-shadow:var(--att-shadow)}
.att-header-info h2{margin:0;font-size:22px;font-weight:800;color:var(--att-br);font-family:"Cairo",sans-serif}
.att-header-info p{margin:4px 0 0;font-size:13px;color:var(--att-muted)}
.att-nav{display:flex;align-items:center;gap:8px;background:#FAF6F0;border:1px solid var(--att-border);border-radius:10px;padding:5px 10px}
.att-nav button{width:32px;height:32px;border:none;border-radius:7px;background:#fff;color:var(--att-br);font-size:18px;cursor:pointer;box-shadow:0 2px 6px rgba(0,0,0,0.06);transition:background .15s, color .15s}
.att-nav button:hover{background:var(--att-gold);color:#fff}
.att-nav .att-date-label{min-width:180px;text-align:center;font-size:13px;font-weight:700;color:var(--att-br)}
/* ── kpis ── */
.att-kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:14px}
.att-kpi{background:#ffffff;border-radius:12px;padding:15px 17px;border:1px solid var(--att-border);box-shadow:var(--att-shadow);position:relative;overflow:hidden;transition:transform .15s, box-shadow .15s}
.att-kpi:hover{transform:translateY(-2px);box-shadow:var(--att-shadow-lg)}
.att-kpi::before{content:"";position:absolute;top:0;right:0;width:5px;height:100%;border-radius:0 14px 14px 0}
.att-kpi.success::before{background:var(--att-green)}
.att-kpi.warning::before{background:var(--att-amber)}
.att-kpi.danger::before{background:var(--att-red)}
.att-kpi.info::before{background:var(--att-gold)}
.att-kpi-icon{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;margin-bottom:10px}
.att-kpi-icon svg{width:21px;height:21px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.att-kpi.success .att-kpi-icon{background:#e8f5ee;color:#257a4c}.att-kpi.warning .att-kpi-icon{background:#fff4df;color:#ad741a}.att-kpi.danger .att-kpi-icon{background:#fff0ef;color:#bd463d}.att-kpi.info .att-kpi-icon{background:#f4ecff;color:#7651a8}
.att-kpi-label{font-size:13px;color:var(--att-muted);font-weight:700}
.att-kpi-value{font-size:32px;font-weight:900;margin:6px 0 2px;line-height:1;font-family:"Cairo",sans-serif;color:var(--att-br)}
.att-kpi-note{font-size:11px;color:var(--att-muted)}
/* ── grid ── */
.att-grid{display:grid;grid-template-columns:1.4fr 0.9fr;gap:14px;margin-bottom:14px}
.att-panel{background:#ffffff;border:1px solid var(--att-border);border-radius:12px;box-shadow:var(--att-shadow);padding:17px}
.att-panel-head{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:13px;padding-bottom:11px;border-bottom:1px solid #f0ebe3}
.att-panel-head h3{margin:0;font-size:16px;font-weight:800;color:var(--att-br);font-family:"Cairo",sans-serif}
.att-panel-head p{margin:4px 0 0;font-size:12px;color:var(--att-muted)}
.att-legend{display:flex;gap:14px;font-size:11px;color:var(--att-muted);align-items:center;font-weight:600}
.att-legend-dot{width:9px;height:9px;border-radius:50%;display:inline-block;margin-left:5px}
/* ── chart ── */
.att-chart-svg{display:block;width:100%;height:175px;overflow:visible}
/* ── alerts ── */
.att-alert{display:flex;gap:12px;padding:12px;border:1px solid #eee6da;background:#fffdf9;border-radius:9px;margin-bottom:8px}
.att-alert:last-child{margin-bottom:0}
.att-alert-icon{flex:0 0 32px;width:32px;height:32px;display:grid;place-items:center;border-radius:50%;font-size:15px}
.att-alert-icon svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.att-alert.late .att-alert-icon{background:rgba(201,144,42,0.15);color:var(--att-amber)}
.att-alert.early .att-alert-icon{background:rgba(192,57,43,0.12);color:var(--att-red)}
.att-alert.clear .att-alert-icon{background:rgba(45,125,83,0.12);color:var(--att-green)}
.att-alert-title{font-weight:700;font-size:13px;color:var(--att-text)}
.att-alert-text{font-size:11px;color:var(--att-muted);margin-top:2px}
.att-link{text-decoration:none;color:inherit}
.att-link:hover .att-alert-title{color:var(--att-br)}
/* ── bottom ── */
.att-bottom{display:grid;grid-template-columns:1.4fr 0.9fr;gap:14px}
/* ── table ── */
.att-table{width:100%;border-collapse:collapse;font-size:12px}
.att-table th{text-align:right;color:var(--att-muted);font-size:12px;font-weight:700;padding:0 4px 10px;border-bottom:2px solid var(--att-border)}
.att-table td{padding:10px 5px;border-bottom:1px solid #f0ebe3;color:var(--att-text)}
.att-table tr:last-child td{border-bottom:0}
.att-table tr:hover td{background:#FAF6F0}
.att-badge{padding:3px 10px;border-radius:99px;font-size:11px;font-weight:700}
.att-badge.in{background:rgba(45,125,83,0.15);color:var(--att-green)}
.att-badge.out{background:rgba(201,144,42,0.15);color:var(--att-amber)}
/* ── donut ── */
.att-donut-wrap{display:flex;align-items:center;gap:20px}
.att-donut{width:130px;height:130px;border-radius:50%;position:relative;flex:0 0 auto;box-shadow:0 4px 15px rgba(107,57,32,0.12)}
.att-donut::after{content:attr(data-total);position:absolute;inset:24px;background:#ffffff;border-radius:50%;display:grid;place-items:center;font-size:20px;font-weight:900;color:var(--att-br);font-family:"Cairo",sans-serif}
.att-shift-list{flex:1;display:flex;flex-direction:column;gap:2px}
.att-shift-row{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid rgba(107,57,32,0.08);font-size:12px}
.att-shift-row:last-child{border-bottom:0}
.att-shift-dot{width:9px;height:9px;border-radius:50%;display:inline-block;margin-left:6px;flex:0 0 auto}
.att-shift-name{color:var(--att-text);font-weight:600}
.att-shift-count{font-weight:800;color:var(--att-br);font-size:13px}
/* ── empty / loading ── */
.att-empty,.att-loading{display:grid;place-items:center;min-height:120px;border:1px dashed var(--att-border);border-radius:10px;color:var(--att-muted);font-size:12px;text-align:center;padding:12px}
.att-loading::before{content:"⏳ ";font-size:18px;display:block;margin-bottom:6px}
/* ── responsive ── */
@media(max-width:900px){
.att-kpis,.att-grid,.att-bottom{grid-template-columns:1fr}
.att-header{flex-direction:column;align-items:flex-start}
.att-nav .att-date-label{min-width:140px}
}
		`;
		(host === document ? document.head : host).appendChild(s);
	}

	/* ──────────────────────────── TREND CHART ── */
	function trendChart(data) {
		const W = 620, H = 200, L = 38, R = 605, T = 14, B = 162;
		if (!data || !data.length) return `<div class="att-empty">لا توجد بيانات للرسم البياني.</div>`;
		const maxVal = Math.max(3, ...data.flatMap((d) => [Number(d.present), Number(d.late)]));
		const px = (i) => L + ((R - L) * i) / Math.max(data.length - 1, 1);
		const py = (v) => B - (Number(v) / maxVal) * (B - T);
		const pathStr = (key) => data.map((d, i) => `${i ? "L" : "M"}${px(i).toFixed(1)} ${py(d[key]).toFixed(1)}`).join(" ");
		const areaStr = (key) => {
			const pts = data.map((d, i) => `${px(i).toFixed(1)},${py(d[key]).toFixed(1)}`);
			return `M${px(0).toFixed(1)},${B} ` + data.map((d, i) => `L${px(i).toFixed(1)},${py(d[key]).toFixed(1)}`).join(" ") + ` L${px(data.length - 1).toFixed(1)},${B} Z`;
		};
		const gridLines = [0, 0.33, 0.67, 1]
			.map((r) => {
				const y = B - r * (B - T);
				return `<line x1="${L}" y1="${y}" x2="${R}" y2="${y}" stroke="rgba(107,57,32,0.12)" stroke-dasharray="4 3"/>
<text x="2" y="${y + 4}" class="att-axis" font-size="10" fill="#7C5C46">${fmt(Math.round(maxVal * r))}</text>`;
			})
			.join("");
		const xLabels = data
			.map((d, i) => `<text x="${px(i).toFixed(1)}" y="195" text-anchor="middle" class="att-axis" font-size="10" fill="#7C5C46">${d.date.slice(8, 10)}</text>`)
			.join("");
		const dots = (key, color) =>
			data.map((d, i) => `<circle cx="${px(i).toFixed(1)}" cy="${py(d[key]).toFixed(1)}" r="3.5" fill="${color}" stroke="#fff" stroke-width="1.5"/>`).join("");
		return `<svg class="att-chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="اتجاه الحضور والتأخير">
<defs>
<linearGradient id="grad-present" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2d7d53" stop-opacity="0.18"/><stop offset="100%" stop-color="#2d7d53" stop-opacity="0"/></linearGradient>
<linearGradient id="grad-late" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#c89c4b" stop-opacity="0.18"/><stop offset="100%" stop-color="#c89c4b" stop-opacity="0"/></linearGradient>
</defs>
<g>${gridLines}</g>
<path d="${areaStr("present")}" fill="url(#grad-present)"/>
<path d="${areaStr("late")}" fill="url(#grad-late)"/>
<path d="${pathStr("present")}" fill="none" stroke="#2d7d53" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
<path d="${pathStr("late")}" fill="none" stroke="#c89c4b" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
${dots("present", "#2d7d53")}${dots("late", "#c89c4b")}
${xLabels}
</svg>`;
	}

	/* ──────────────────────────── DONUT CHART ── */
	function shiftDonut(data) {
		const total = data.reduce((s, d) => s + Number(d.count || 0), 0);
		if (!total) return `<div class="att-empty">لا توجد سجلات حضور في اليوم المحدد.</div>`;
		let cur = 0;
		const parts = data.map((d, i) => {
			const start = (cur / total) * 100;
			cur += Number(d.count);
			return `${COLORS[i % COLORS.length]} ${start}% ${(cur / total) * 100}%`;
		}).join(", ");
		const rows = data
			.map((d, i) => `
<div class="att-shift-row">
<span><span class="att-shift-dot" style="background:${COLORS[i % COLORS.length]}"></span><span class="att-shift-name">${esc(d.shift || "دون مناوبة")}</span></span>
<span class="att-shift-count">${fmt(d.count)}</span>
</div>`)
			.join("");
		return `<div class="att-donut-wrap">
<div class="att-donut" data-total="${fmt(total)}" style="background:conic-gradient(${parts})"></div>
<div class="att-shift-list">${rows}</div>
</div>`;
	}

	/* ──────────────────────────── MAIN RENDER ── */
	function renderData(root, payload) {
		const { period, metrics, trend, shift_summary: shifts, alerts, recent_checkins: checkins } = payload;
		const icon = (name) => ({
			present: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="m16 11 2 2 4-4"/></svg>`,
			late: `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8"/><path d="M12 8v5l3 2"/><path d="M12 2v2"/></svg>`,
			early: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h5a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-5"/><path d="m10 17 5-5-5-5"/><path d="M15 12H3"/></svg>`,
			absent: `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/></svg>`,
		})[name];
		const alertIcon = (kind) => kind === "late"
			? `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8"/><path d="M12 8v5l3 2"/></svg>`
			: kind === "early"
				? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 8 4-4 4 4"/><path d="M13 4v11"/><path d="M5 20h14"/></svg>`
				: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg>`;

		const kpis = [
			{ cls: "success", icon: icon("present"), label: "الحاضرون اليوم", value: metrics.present, note: "سجلات حضور معتمدة" },
			{ cls: "warning", icon: icon("late"), label: "حالات التأخير", value: metrics.late, note: "بعد فترة السماح المحددة" },
			{ cls: "danger",  icon: icon("early"), label: "انصراف مبكر",   value: metrics.early_exit, note: "خروج قبل وقت الانتهاء" },
			{ cls: "info",    icon: icon("absent"), label: "حالات الغياب",   value: metrics.absent, note: "سجلات غياب معتمدة" },
		];

		const kpisHtml = kpis.map((k) => `
<div class="att-kpi ${k.cls}">
<div class="att-kpi-icon">${k.icon}</div>
<div class="att-kpi-label">${k.label}</div>
<div class="att-kpi-value">${fmt(k.value)}</div>
<div class="att-kpi-note">${k.note}</div>
</div>`).join("");

		const alertsHtml = alerts.map((a) => `
<div class="att-alert ${a.kind}">
<div class="att-alert-icon">${alertIcon(a.kind)}</div>
<div>${a.name
	? `<a class="att-link" href="/desk/attendance/${encodeURIComponent(a.name)}">`
	: ""}<div class="att-alert-title">${esc(a.title)}</div>${a.name ? "</a>" : ""}<div class="att-alert-text">${esc(a.text)}</div>
</div></div>`).join("");

		const checkinsHtml = checkins.length
			? `<table class="att-table">
<thead><tr>
<th>الموظف</th><th>الوقت</th><th>النوع</th><th>المناوبة</th>
</tr></thead>
<tbody>
${checkins.map((c) => `<tr>
<td><b>${esc(c.employee_name || c.employee)}</b></td>
<td style="font-variant-numeric:tabular-nums">${esc(String(c.time || "").slice(11, 19))}</td>
<td><span class="att-badge ${c.log_type === "OUT" ? "out" : "in"}">${c.log_type === "OUT" ? "خروج" : "دخول"}</span></td>
<td>${esc(c.shift || "—")}</td>
</tr>`).join("")}
</tbody></table>`
			: `<div class="att-empty">لا توجد حركات دخول أو خروج في اليوم المحدد.</div>`;

		root.innerHTML = `
<div class="att-wrap">
<!-- HEADER -->
<div class="att-header">
<div class="att-header-info">
<h2>لوحة الحضور والانصراف</h2>
<p>متابعة مباشرة لسجلات الحضور والمخالفات اليومية</p>
</div>
<div class="att-nav">
<button type="button" data-shift="-1" aria-label="اليوم السابق">‹</button>
<span class="att-date-label">${dateLabel(period.date)}</span>
<button type="button" data-shift="1" aria-label="اليوم التالي">›</button>
</div>
</div>

<!-- KPIs -->
<div class="att-kpis">${kpisHtml}</div>

<!-- CHARTS ROW -->
<div class="att-grid">
<section class="att-panel">
<div class="att-panel-head">
<div><h3>اتجاه الحضور والتأخير</h3><p>آخر 7 أيام حتى التاريخ المحدد</p></div>
<div class="att-legend">
<span><span class="att-legend-dot" style="background:#0b5e3b"></span>حضور</span>
<span><span class="att-legend-dot" style="background:#c89c4b"></span>تأخير</span>
</div>
</div>
${trendChart(trend)}
</section>
<section class="att-panel">
<div class="att-panel-head">
<div><h3>تنبيهات اليوم</h3><p>التأخير والانصراف المبكر</p></div>
</div>
<div>${alertsHtml}</div>
</section>
</div>

<!-- BOTTOM ROW -->
<div class="att-bottom">
<section class="att-panel">
<div class="att-panel-head">
<div><h3>آخر حركات الدخول والخروج</h3><p>الحركات المسجلة في اليوم المحدد</p></div>
</div>
${checkinsHtml}
</section>
<section class="att-panel">
<div class="att-panel-head">
<div><h3>الحضور حسب المناوبة</h3><p>الموظفون الحاضرون اليوم</p></div>
</div>
${shiftDonut(shifts)}
</section>
</div>

</div>`;

		root.querySelectorAll("[data-shift]").forEach((btn) =>
			btn.addEventListener("click", () => load(root, shiftDate(period.date, Number(btn.dataset.shift))))
		);
	}

	/* ──────────────────────────── LOAD ── */
	function load(root, attendanceDate) {
		root.innerHTML = `<div class="att-loading">جارٍ تحميل ملخص الحضور والانصراف…</div>`;
		frappe
			.call({ method: "lib_biotime_integration.attendance_dashboard.get_attendance_dashboard_data", args: { attendance_date: attendanceDate } })
			.then((r) => renderData(root, r.message))
			.catch(() => {
				root.innerHTML = `<div class="att-loading">⚠️ تعذر تحميل لوحة الحضور. تأكد من صلاحية عرض سجلات الحضور ثم أعد المحاولة.</div>`;
			});
	}

	function render(root) {
		if (!root) return;
		installStyle(root);
		load(root, new Date().toISOString().slice(0, 10));
	}

	window.libAttendanceDashboard = { render };

	/* ── fallback mount on Shift & Attendance workspace ── */
	function isAttendanceWorkspace() {
		const route = (frappe.get_route && frappe.get_route()[0]) || "";
		const n = decodeURIComponent(route).toLowerCase();
		return n === "shift-&-attendance" || n === "shift-and-attendance";
	}

	function mountWorkspaceDashboard() {
		if (!isAttendanceWorkspace()) return;
		const container = document.querySelector(".layout-main-section .editor-js-container");
		if (!container || container.querySelector(".custom-block-widget-box")) return;
		let root = container.querySelector("#lib-attendance-dashboard-fallback");
		if (!root) {
			root = document.createElement("div");
			root.id = "lib-attendance-dashboard-fallback";
			root.setAttribute("aria-live", "polite");
			container.appendChild(root);
			render(root);
		}
	}

	function scheduleWorkspaceDashboard() {
		[0, 250, 800].forEach((d) => setTimeout(mountWorkspaceDashboard, d));
	}

	if (window.frappe && frappe.router) frappe.router.on("change", scheduleWorkspaceDashboard);
	if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", scheduleWorkspaceDashboard);
	else scheduleWorkspaceDashboard();
})();
