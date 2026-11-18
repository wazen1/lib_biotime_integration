"""Safe, pull-based synchronization from ZKT BioTime into Employee Checkin."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import frappe
import requests
from frappe import _
from frappe.utils.password import set_encrypted_password
from frappe.utils import add_to_date, cint, get_datetime, now_datetime


API_TIMEOUT_SECONDS = 30
PAGE_SIZE = 100
UNKNOWN_PUNCH_DUPLICATE_WINDOW_SECONDS = 120
DEFAULT_TIMEZONE = "Africa/Tripoli"


def _settings():
	return frappe.get_single("BioTime Integration Settings")


def _validate_timezone(timezone: str | None) -> str:
	"""Return a valid IANA timezone configured for BioTime."""
	timezone = (timezone or DEFAULT_TIMEZONE).strip()
	try:
		ZoneInfo(timezone)
	except ZoneInfoNotFoundError:
		frappe.throw(_("المنطقة الزمنية في إعدادات BioTime غير صالحة: {0}").format(timezone))
	return timezone


def ensure_site_timezone(settings=None) -> str:
	"""Keep Frappe and BioTime on one timezone so naive device times stay correct.

	BioTime returns local wall-clock timestamps without a UTC offset. Frappe also
	stores Datetime fields as naive site-local values, so both systems must use the
	same IANA timezone. This changes display/interpretation only; it must not shift
	the already-correct punch values stored in the database.
	"""
	settings = settings or _settings()
	timezone = _validate_timezone(settings.timezone)
	previous_timezone = frappe.db.get_single_value("System Settings", "time_zone")
	if previous_timezone != timezone:
		frappe.db.set_single_value("System Settings", "time_zone", timezone)
		# Existing users can retain the old site timezone as an explicit preference,
		# which would keep rendering check-ins incorrectly for those accounts.
		# Only migrate users matching the former site value; preserve intentional
		# preferences for every other timezone.
		if previous_timezone:
			user = frappe.qb.DocType("User")
			(
				frappe.qb.update(user)
				.set(user.time_zone, timezone)
				.where((user.enabled == 1) & (user.time_zone == previous_timezone))
			).run()
		frappe.clear_cache()
	return timezone


def _punch_time(value: str | datetime, timezone: str) -> datetime:
	"""Normalize offset-aware API values; treat naive values as BioTime local time."""
	punch_time = get_datetime(value)
	if punch_time.tzinfo is not None:
		punch_time = punch_time.astimezone(ZoneInfo(timezone)).replace(tzinfo=None)
	return punch_time.replace(microsecond=0)


def _token(settings, *, required: bool = True) -> str | None:
	token = settings.get_password("api_token", raise_exception=False)
	if not token and required:
		frappe.throw(_("لم يتم حفظ رمز JWT في إعدادات BioTime."))
	return token


def _authenticate(settings) -> str:
	"""Create and persist a fresh JWT using the configured API account."""
	username = (settings.api_username or "").strip()
	password = settings.get_password("api_password", raise_exception=False)
	if not username or not password:
		frappe.throw(
			_("انتهت صلاحية رمز BioTime. أدخل اسم مستخدم API وكلمة المرور لتجديده تلقائيًا.")
		)

	try:
		response = requests.post(
			_api_url(settings, "/jwt-api-token-auth/"),
			json={"username": username, "password": password},
			timeout=API_TIMEOUT_SECONDS,
			verify=bool(cint(settings.verify_ssl)),
		)
	except requests.RequestException as error:
		frappe.throw(_("تعذر تجديد رمز BioTime: {0}").format(error))

	if response.status_code in {400, 401, 403}:
		frappe.throw(_("اسم مستخدم BioTime أو كلمة المرور غير صحيحة."))
	if not response.ok:
		frappe.throw(_("فشل تجديد رمز BioTime (HTTP {0}).").format(response.status_code))

	try:
		payload = response.json()
	except ValueError:
		frappe.throw(_("استجابة مصادقة BioTime ليست بصيغة JSON صالحة."))

	token = payload.get("token") or payload.get("access")
	if not token:
		frappe.throw(_("لم تُرجع استجابة BioTime رمز JWT."))

	set_encrypted_password(settings.doctype, settings.name, token, "api_token")
	return token


def _api_url(settings, path: str) -> str:
	base_url = (settings.base_url or "").strip().rstrip("/")
	if not base_url:
		frappe.throw(_("أدخل رابط خادم BioTime أولاً."))
	return f"{base_url}/{path.lstrip('/')}"


def _request_transactions(settings, sync_from, sync_to, employee_id: str) -> list[dict[str, Any]]:
	"""Fetch every available transaction in the requested time range."""
	url = _api_url(settings, "/iclock/api/transactions/")
	token = _token(settings, required=False) or _authenticate(settings)
	transactions: list[dict[str, Any]] = []
	page = 1

	while True:
		params = {"page": page, "page_size": PAGE_SIZE, "emp_code": employee_id}
		if sync_from:
			params["start_time"] = get_datetime(sync_from).strftime("%Y-%m-%d %H:%M:%S")
		if sync_to:
			params["end_time"] = get_datetime(sync_to).strftime("%Y-%m-%d %H:%M:%S")

		def request_page(jwt_token):
			try:
				return requests.get(
					url,
					headers={"Accept": "application/json", "Authorization": f"JWT {jwt_token}"},
					params=params,
					timeout=API_TIMEOUT_SECONDS,
					verify=bool(cint(settings.verify_ssl)),
				)
			except requests.RequestException as error:
				frappe.throw(_("تعذر الاتصال بخادم BioTime: {0}").format(error))

		response = request_page(token)

		if response.status_code in {401, 403}:
			token = _authenticate(settings)
			response = request_page(token)
			if response.status_code in {401, 403}:
				frappe.throw(_("حساب BioTime لا يملك صلاحية قراءة الحركات."))
		if not response.ok:
			frappe.throw(_("فشل BioTime في جلب الحركات (HTTP {0}).").format(response.status_code))

		try:
			payload = response.json()
		except ValueError:
			frappe.throw(_("استجابة BioTime ليست بصيغة JSON صالحة."))

		rows = payload.get("data") or payload.get("results") or []
		if not isinstance(rows, list):
			frappe.throw(_("صيغة حركات BioTime غير متوقعة."))
		transactions.extend(rows)

		if not payload.get("next") or not rows:
			break
		page += 1

	return transactions


def _log_type(transaction: dict[str, Any]) -> str | None:
	display = (transaction.get("punch_state_display") or "").strip().lower()
	if "out" in display or "خروج" in display:
		return "OUT"
	if "in" in display or "دخول" in display:
		return "IN"

	return {
		"0": "IN",
		"1": "OUT",
		"2": "OUT",  # break out
		"3": "IN",  # break in
		"4": "IN",  # overtime in
		"5": "OUT",  # overtime out
	}.get(str(transaction.get("punch_state", "")).strip())


def _infer_unknown_log_type(employee: str, punch_time) -> str:
	"""Infer devices configured with BioTime punch state 255 without creating false exits.

	The first punch of a day is IN. Repeated face reads inside two minutes keep the
	same type. A later punch alternates from the last classified event.
	"""
	punch_time = get_datetime(punch_time).replace(microsecond=0)
	day_start = punch_time.replace(hour=0, minute=0, second=0)
	previous = frappe.get_all(
		"Employee Checkin",
		filters={
			"employee": employee,
			"time": ["between", [day_start, punch_time]],
			"log_type": ["in", ["IN", "OUT"]],
		},
		fields=["time", "log_type"],
		order_by="time desc",
		limit_page_length=1,
	)
	if not previous:
		return "IN"

	last = previous[0]
	elapsed = (punch_time - get_datetime(last.time)).total_seconds()
	if elapsed <= UNKNOWN_PUNCH_DUPLICATE_WINDOW_SECONDS:
		return last.log_type
	return "OUT" if last.log_type == "IN" else "IN"


def _payload_hash(transaction: dict[str, Any]) -> str:
	encoded = json.dumps(transaction, sort_keys=True, ensure_ascii=False, default=str).encode()
	return hashlib.sha256(encoded).hexdigest()


def _create_exception(sync_run, raw_transaction, exception_type: str, details: str, employee: str | None = None):
	return frappe.get_doc(
		{
			"doctype": "BioTime Sync Exception",
			"sync_run": sync_run.name,
			"raw_transaction": raw_transaction.name if raw_transaction else None,
			"exception_type": exception_type,
			"employee": employee,
			"details": details,
		}
	).insert(ignore_permissions=True)


def _insert_raw(sync_run, transaction: dict[str, Any], employee: str | None = None, timezone=None):
	transaction_id = str(transaction.get("id") or "").strip()
	biotime_employee_id = str(transaction.get("emp_code") or "").strip()
	punch_time = transaction.get("punch_time")
	if not transaction_id or not biotime_employee_id or not punch_time:
		return None

	return frappe.get_doc(
		{
			"doctype": "BioTime Raw Transaction",
			"sync_run": sync_run.name,
			"transaction_id": transaction_id,
			"biotime_employee_id": biotime_employee_id,
			"punch_time": _punch_time(punch_time, timezone or DEFAULT_TIMEZONE),
			"raw_punch_type": transaction.get("punch_state_display") or transaction.get("punch_state"),
			"parsed_log_type": _log_type(transaction),
			"employee": employee,
			"processing_status": "بانتظار المعالجة",
			"payload_hash": _payload_hash(transaction),
			"raw_payload": json.dumps(transaction, ensure_ascii=False, default=str),
		}
	).insert(ignore_permissions=True)


def _mapped_employees() -> dict[str, str]:
	rows = frappe.get_all(
		"BioTime Employee Mapping",
		filters={"is_active": 1},
		fields=["employee", "biotime_employee_id"],
	)
	return {str(row.biotime_employee_id): row.employee for row in rows if row.biotime_employee_id}


def _get_sync_range(settings):
	if settings.last_successful_sync:
		return get_datetime(settings.last_successful_sync) - timedelta(minutes=2), now_datetime()
	if settings.initial_sync_from:
		return get_datetime(settings.initial_sync_from), now_datetime()
	# A first run deliberately imports only recent data unless the user specifies a start time.
	return add_to_date(now_datetime(), days=-1), now_datetime()


def _is_due(settings) -> bool:
	if not settings.last_successful_sync:
		return True
	return now_datetime() >= get_datetime(settings.last_successful_sync) + timedelta(
		minutes=max(cint(settings.sync_interval_minutes), 1)
	)


def _create_checkin(employee: str, transaction: dict[str, Any], log_type: str | None, timezone=None):
	punch_time = _punch_time(transaction["punch_time"], timezone or DEFAULT_TIMEZONE)
	log_type = log_type or _infer_unknown_log_type(employee, punch_time)
	if frappe.db.exists("Employee Checkin", {"employee": employee, "time": punch_time, "log_type": log_type}):
		return None

	return frappe.get_doc(
		{
			"doctype": "Employee Checkin",
			"employee": employee,
			"time": punch_time,
			"log_type": log_type,
			"device_id": transaction.get("terminal_sn") or transaction.get("terminal_alias"),
		}
	).insert(ignore_permissions=True)


def _sync(
	*,
	scheduled: bool = False,
	sync_from=None,
	sync_to=None,
	employee_ids: list[str] | None = None,
) -> dict[str, Any]:
	settings = _settings()
	timezone = ensure_site_timezone(settings)
	if scheduled and not settings.enabled:
		return {"skipped": True, "reason": "disabled"}
	if scheduled and not _is_due(settings):
		return {"skipped": True, "reason": "not_due"}

	if sync_from is None or sync_to is None:
		sync_from, sync_to = _get_sync_range(settings)
	sync_run = frappe.get_doc(
		{
			"doctype": "BioTime Sync Run",
			"started_on": now_datetime(),
			"sync_from": sync_from,
			"sync_to": sync_to,
			"status": "قيد التشغيل",
		}
	).insert(ignore_permissions=True)
	# Keep the audit record even when the API call fails and the import transaction is rolled back.
	frappe.db.commit()

	result = {"received": 0, "imported": 0, "duplicates": 0, "exceptions": 0}
	try:
		mappings = _mapped_employees()
		if employee_ids is not None:
			mappings = {key: value for key, value in mappings.items() if key in set(employee_ids)}
		transactions = []
		# The integration only asks BioTime for mapped employees. This avoids importing
		# unrelated staff data and prevents avoidable exception records.
		for biotime_employee_id in mappings:
			transactions.extend(_request_transactions(settings, sync_from, sync_to, biotime_employee_id))
		result["received"] = len(transactions)

		for transaction in transactions:
			transaction_id = str(transaction.get("id") or "").strip()
			biotime_employee_id = str(transaction.get("emp_code") or "").strip()
			if not transaction_id or not biotime_employee_id or not transaction.get("punch_time"):
				result["exceptions"] += 1
				_create_exception(sync_run, None, "وقت غير صالح", "حركة BioTime لا تحتوي على رقم أو موظف أو وقت بصمة.")
				continue
			if frappe.db.exists("BioTime Raw Transaction", {"transaction_id": transaction_id}):
				result["duplicates"] += 1
				continue

			employee = mappings.get(biotime_employee_id)
			raw = _insert_raw(sync_run, transaction, employee, timezone)
			if not raw:
				result["exceptions"] += 1
				_create_exception(sync_run, None, "وقت غير صالح", f"تعذر حفظ حركة BioTime رقم {transaction_id}.")
				continue
			if not employee:
				raw.db_set("processing_status", "استثناء", update_modified=False)
				raw.db_set("error_message", "لا توجد مطابقة لموظف BioTime.", update_modified=False)
				_create_exception(sync_run, raw, "موظف غير مربوط", f"رقم BioTime: {biotime_employee_id}")
				result["exceptions"] += 1
				continue
			if not cint(settings.allow_auto_checkin_creation):
				raw.db_set("processing_status", "تمت المطابقة", update_modified=False)
				continue

			try:
				checkin = _create_checkin(employee, transaction, _log_type(transaction), timezone)
			except Exception as error:
				frappe.log_error(frappe.get_traceback(), "BioTime Employee Checkin import")
				raw.db_set("processing_status", "استثناء", update_modified=False)
				raw.db_set("error_message", str(error), update_modified=False)
				_create_exception(sync_run, raw, "خطأ آخر", str(error), employee)
				result["exceptions"] += 1
				continue

			if not checkin:
				raw.db_set("processing_status", "مكرر", update_modified=False)
				result["duplicates"] += 1
				continue
			raw.db_set("parsed_log_type", checkin.log_type, update_modified=False)
			raw.db_set("employee_checkin", checkin.name, update_modified=False)
			raw.db_set("processing_status", "تم الاستيراد", update_modified=False)
			result["imported"] += 1

		sync_run.update(
			{
				"finished_on": now_datetime(),
				"status": "مكتملة مع استثناءات" if result["exceptions"] else "مكتملة",
				"received_count": result["received"],
				"imported_count": result["imported"],
				"duplicate_count": result["duplicates"],
				"exception_count": result["exceptions"],
			}
		)
		sync_run.save(ignore_permissions=True)
		settings.db_set("last_successful_sync", sync_to, update_modified=False)
		settings.db_set(
			"last_sync_message",
			"تمت مزامنة BioTime: {0} مستلمة، {1} مستوردة، {2} مكررة، {3} استثناءات.".format(
				result["received"], result["imported"], result["duplicates"], result["exceptions"]
			),
			update_modified=False,
		)
		# When a shift has ended, update only the standard HRMS attendance process.
		# It will ignore today until the configured checkout buffer has elapsed.
		from hrms.hr.doctype.shift_type.shift_type import update_last_sync_of_checkin

		update_last_sync_of_checkin()
		for shift_name in {
			frappe.db.get_value("Employee Checkin", raw.employee_checkin, "shift")
			for raw in frappe.get_all(
				"BioTime Raw Transaction",
				filters={"sync_run": sync_run.name, "employee_checkin": ["is", "set"]},
				fields=["employee_checkin"],
			)
			if raw.employee_checkin
		} - {None}:
			frappe.get_doc("Shift Type", shift_name).process_auto_attendance()
		frappe.db.commit()
		return {"sync_run": sync_run.name, **result}
	except Exception as error:
		frappe.db.rollback()
		failed_run = frappe.get_doc("BioTime Sync Run", sync_run.name)
		failed_run.db_set("finished_on", now_datetime(), update_modified=False)
		failed_run.db_set("status", "فشلت", update_modified=False)
		failed_run.db_set("error_summary", str(error), update_modified=False)
		settings.db_set("last_sync_message", f"فشلت مزامنة BioTime: {error}", update_modified=False)
		frappe.db.commit()
		raise


@frappe.whitelist()
def sync_now():
	"""Run a user-requested synchronization from the Attendance workspace."""
	frappe.only_for(("HR Manager", "System Manager"))
	return _sync()


@frappe.whitelist()
def backfill_previous_day(biotime_employee_id: str):
	"""Import only the previous calendar day for one mapped BioTime employee."""
	frappe.only_for(("HR Manager", "System Manager"))
	biotime_employee_id = str(biotime_employee_id).strip()
	if biotime_employee_id not in _mapped_employees():
		frappe.throw(_("لا توجد مطابقة نشطة لرقم BioTime المحدد."))
	now = now_datetime()
	previous_day = (now - timedelta(days=1)).date()
	return _sync(
		sync_from=datetime.combine(previous_day, time.min),
		sync_to=now,
		employee_ids=[biotime_employee_id],
	)


def scheduled_sync():
	"""Scheduler entry point; respects both the setting and the chosen interval."""
	try:
		return _sync(scheduled=True)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "BioTime scheduled synchronization")


@frappe.whitelist()
def repair_unknown_log_types():
	"""Repair imported BioTime 255 events and align the site with Libya time."""
	frappe.only_for(("HR Manager", "System Manager"))
	old_timezone = frappe.db.get_single_value("System Settings", "time_zone")
	frappe.db.set_single_value("BioTime Integration Settings", "timezone", DEFAULT_TIMEZONE)
	ensure_site_timezone(frappe.get_single("BioTime Integration Settings"))

	repaired = 0
	rows = frappe.get_all(
		"BioTime Raw Transaction",
		filters={"employee_checkin": ["is", "set"], "parsed_log_type": ["is", "not set"]},
		fields=["name", "employee", "employee_checkin", "punch_time"],
		order_by="punch_time asc, creation asc",
		limit_page_length=0,
	)
	for row in rows:
		if not row.employee or not frappe.db.exists("Employee Checkin", row.employee_checkin):
			continue
		log_type = _infer_unknown_log_type(row.employee, row.punch_time)
		frappe.db.set_value("Employee Checkin", row.employee_checkin, "log_type", log_type, update_modified=False)
		frappe.db.set_value("BioTime Raw Transaction", row.name, "parsed_log_type", log_type, update_modified=False)
		repaired += 1

	frappe.clear_cache()
	frappe.db.commit()
	return {"old_timezone": old_timezone, "timezone": DEFAULT_TIMEZONE, "repaired": repaired}
