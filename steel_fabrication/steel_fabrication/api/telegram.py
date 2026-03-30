import frappe
import json
import requests
import time
from frappe import _
from frappe.utils import today, fmt_money, flt

# Telegram API base URL
TELEGRAM_API = "https://api.telegram.org/bot{token}"

# Vietnamese doctype names for Telegram messages
DOCTYPE_VN = {
	"Sales Order": "Đơn hàng bán",
	"Purchase Order": "Đơn mua hàng",
	"Payment Entry": "Phiếu thu/chi",
}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def webhook():
	"""Handle incoming Telegram webhook updates.

	Telegram sends callback_query when user taps an inline button.
	Parse the callback data to determine action:
	- Format: "approve:{doctype}:{docname}" or "reject:{doctype}:{docname}"
	"""
	try:
		data = frappe.request.get_data(as_text=True)
		if not data:
			return {"ok": True}

		update = json.loads(data)
	except (json.JSONDecodeError, Exception):
		frappe.log_error("Telegram webhook: invalid JSON payload")
		return {"ok": True}

	# Handle callback queries (inline button taps)
	callback_query = update.get("callback_query")
	if not callback_query:
		# Not a callback query (could be a regular message), acknowledge
		return {"ok": True}

	callback_data = callback_query.get("data", "")
	callback_id = callback_query.get("id")
	message = callback_query.get("message", {})
	chat_id = str(message.get("chat", {}).get("id", ""))

	# Validate chat_id matches configured director
	settings = _get_settings()
	if not settings:
		_answer_callback(callback_id, "Bot chưa được cấu hình")
		return {"ok": True}

	if chat_id != str(settings.telegram_chat_id):
		_answer_callback(callback_id, "Bạn không có quyền thực hiện thao tác này")
		return {"ok": True}

	# Parse callback data: "approve:Sales Order:SO-00001" or "reject:Sales Order:SO-00001"
	parts = callback_data.split(":", 2)
	if len(parts) != 3:
		_answer_callback(callback_id, "Dữ liệu không hợp lệ")
		return {"ok": True}

	action, doctype, docname = parts

	if action not in ("approve", "reject"):
		_answer_callback(callback_id, "Thao tác không hợp lệ")
		return {"ok": True}

	# Check document exists
	if not frappe.db.exists(doctype, docname):
		_answer_callback(callback_id, "Không tìm thấy chứng từ")
		return {"ok": True}

	# Apply workflow action
	workflow_action = "Approve" if action == "approve" else "Reject"
	result = _apply_workflow_action(doctype, docname, workflow_action)

	# Answer the callback query (removes loading indicator on button)
	_answer_callback(callback_id, result)

	# Update the original message to show result
	message_id = message.get("message_id")
	if message_id:
		status_emoji = "\u2705" if action == "approve" else "\u274c"
		status_text = "ĐÃ DUYỆT" if action == "approve" else "ĐÃ TỪ CHỐI"
		_edit_message_reply_markup(chat_id, message_id, None)
		send_message(
			chat_id,
			f"{status_emoji} *{_escape_markdown(doctype)}* `{_escape_markdown(docname)}`: {status_text}",
		)

	return {"ok": True}


def send_message(chat_id, text, reply_markup=None):
	"""Send a Telegram message.

	Args:
		chat_id: Telegram chat ID
		text: Message text (supports Telegram MarkdownV2)
		reply_markup: Optional inline keyboard dict for approval buttons
	"""
	settings = _get_settings()
	if not settings:
		return False

	token = _get_bot_token()
	if not token:
		return False

	url = TELEGRAM_API.format(token=token) + "/sendMessage"
	payload = {
		"chat_id": chat_id,
		"text": text,
		"parse_mode": "MarkdownV2",
	}

	if reply_markup:
		payload["reply_markup"] = json.dumps(reply_markup)

	return _make_request(url, payload)


def send_approval_request(doctype, docname, details):
	"""Send an approval request with inline Approve/Reject buttons.

	Args:
		doctype: e.g. "Sales Order"
		docname: e.g. "SO-00001"
		details: Additional details string to include in message
	"""
	settings = _get_settings()
	if not settings or not settings.telegram_chat_id:
		return False

	doctype_vn = DOCTYPE_VN.get(doctype, doctype)

	text_parts = [
		f"\U0001f4cb *{_escape_markdown(doctype_vn)} chờ duyệt*",
		f"So: `{_escape_markdown(docname)}`",
	]
	if details:
		text_parts.append(_escape_markdown(details))

	text = "\n".join(text_parts)

	reply_markup = {
		"inline_keyboard": [
			[
				{
					"text": "\u2705 Duyệt",
					"callback_data": f"approve:{doctype}:{docname}",
				},
				{
					"text": "\u274c Từ chối",
					"callback_data": f"reject:{doctype}:{docname}",
				},
			]
		]
	}

	return send_message(settings.telegram_chat_id, text, reply_markup=reply_markup)


def send_notification(text):
	"""Send a simple notification (no buttons) to the director."""
	settings = _get_settings()
	if not settings or not settings.telegram_chat_id:
		return False

	return send_message(settings.telegram_chat_id, _escape_markdown(text))


def send_daily_summary():
	"""Scheduled job: send daily production summary.

	Called by scheduler_events in hooks.py (daily_long).
	"""
	settings = _get_settings()
	if not settings or not settings.telegram_chat_id:
		return

	date = today()

	# Production: completed Job Cards today
	total_qty = flt(
		frappe.db.sql(
			"""
			SELECT COALESCE(SUM(total_completed_qty), 0)
			FROM `tabJob Card`
			WHERE docstatus = 1
			AND DATE(modified) = %s
			AND status = 'Completed'
		""",
			date,
		)[0][0]
	)

	# Scrap: Stock Entry items with is_scrap_item today
	total_scrap = flt(
		frappe.db.sql(
			"""
			SELECT COALESCE(SUM(sei.qty), 0)
			FROM `tabStock Entry Detail` sei
			JOIN `tabStock Entry` se ON se.name = sei.parent
			WHERE se.docstatus = 1
			AND DATE(se.posting_date) = %s
			AND sei.is_scrap_item = 1
		""",
			date,
		)[0][0]
	)

	# Scrap percentage
	total_production_qty = total_qty + total_scrap
	scrap_pct = (total_scrap / total_production_qty * 100) if total_production_qty else 0

	# Work Orders completed today
	completed_wos = frappe.db.count(
		"Work Order",
		filters={
			"status": "Completed",
			"docstatus": 1,
			"modified": ["between", [f"{date} 00:00:00", f"{date} 23:59:59"]],
		},
	)

	# Work Orders in progress
	active_wos = frappe.db.count(
		"Work Order",
		filters={
			"status": ["in", ["In Process", "Not Started"]],
			"docstatus": 1,
		},
	)

	# Revenue: Sales Invoices posted today
	revenue = flt(
		frappe.db.sql(
			"""
			SELECT COALESCE(SUM(grand_total), 0)
			FROM `tabSales Invoice`
			WHERE docstatus = 1
			AND DATE(posting_date) = %s
		""",
			date,
		)[0][0]
	)

	# Pending approvals across key doctypes
	pending_approvals = 0
	for dt in ["Sales Order", "Purchase Order", "Payment Entry"]:
		try:
			pending_approvals += frappe.db.count(
				dt,
				filters={
					"docstatus": 0,
					"workflow_state": ["like", "%Pending%"],
				},
			)
		except Exception:
			pass

	# Format revenue
	revenue_str = fmt_money(revenue, currency="VND")

	# Build summary message
	lines = [
		f"\U0001f4ca *Tổng kết sản xuất ngày {_escape_markdown(date)}*",
		"",
		f"\U0001f3ed Sản lượng: {_escape_markdown(str(int(total_qty)))} sản phẩm",
		f"\u267b\ufe0f Phế liệu: {_escape_markdown(f'{total_scrap:.1f}')} kg \\({_escape_markdown(f'{scrap_pct:.1f}')}%\\)",
		f"\U0001f4e6 Lệnh SX hoàn thành: {_escape_markdown(str(completed_wos))}",
		f"\u23f3 Lệnh SX đang chạy: {_escape_markdown(str(active_wos))}",
		f"\U0001f4b0 Doanh thu: {_escape_markdown(revenue_str)}",
		f"\U0001f4dd Chờ duyệt: {_escape_markdown(str(pending_approvals))}",
	]

	text = "\n".join(lines)
	send_message(settings.telegram_chat_id, text)


def _get_settings():
	"""Get Telegram settings from Steel Fabrication Settings."""
	try:
		settings = frappe.get_cached_doc("Steel Fabrication Settings")
	except Exception:
		frappe.log_error("Steel Fabrication Settings not found")
		return None

	if not settings.telegram_bot_token:
		frappe.log_error("Telegram bot token not configured")
		return None

	return settings


def _get_bot_token():
	"""Get decrypted bot token from settings."""
	try:
		return frappe.utils.password.get_decrypted_password(
			"Steel Fabrication Settings",
			"Steel Fabrication Settings",
			"telegram_bot_token",
		)
	except Exception:
		frappe.log_error("Failed to decrypt Telegram bot token")
		return None


def _apply_workflow_action(doctype, docname, action):
	"""Apply a workflow action (Approve/Reject) to a document.

	Runs as Administrator (the bot acts on behalf of the director).

	Returns: success message or error string
	"""
	try:
		doc = frappe.get_doc(doctype, docname)

		# Idempotency: check if already in final state
		workflow_state = getattr(doc, "workflow_state", None)
		if workflow_state:
			state_lower = workflow_state.lower()
			if action == "Approve" and "approved" in state_lower:
				return "Đã duyệt rồi"
			if action == "Reject" and ("rejected" in state_lower or "cancelled" in state_lower):
				return "Đã từ chối rồi"

		# Run as Administrator
		frappe.set_user("Administrator")
		try:
			from frappe.model.workflow import apply_workflow

			apply_workflow(doc, action)
			frappe.db.commit()
		finally:
			frappe.set_user("Guest")

		if action == "Approve":
			return f"Đã duyệt {docname}"
		else:
			return f"Đã từ chối {docname}"

	except Exception as e:
		frappe.log_error(f"Telegram workflow action failed: {doctype} {docname} {action}")
		error_msg = str(e)
		if len(error_msg) > 100:
			error_msg = error_msg[:100]
		return f"Lỗi: {error_msg}"


def _answer_callback(callback_id, text):
	"""Answer a Telegram callback query to dismiss the loading indicator."""
	if not callback_id:
		return

	token = _get_bot_token()
	if not token:
		return

	url = TELEGRAM_API.format(token=token) + "/answerCallbackQuery"
	payload = {
		"callback_query_id": callback_id,
		"text": text,
	}
	_make_request(url, payload)


def _edit_message_reply_markup(chat_id, message_id, reply_markup):
	"""Edit the reply markup of an existing message (e.g., remove buttons)."""
	token = _get_bot_token()
	if not token:
		return

	url = TELEGRAM_API.format(token=token) + "/editMessageReplyMarkup"
	payload = {
		"chat_id": chat_id,
		"message_id": message_id,
	}
	if reply_markup:
		payload["reply_markup"] = json.dumps(reply_markup)
	else:
		payload["reply_markup"] = json.dumps({"inline_keyboard": []})

	_make_request(url, payload)


def _make_request(url, payload, retry=True):
	"""Make a POST request to Telegram API with error handling.

	Handles:
	- Invalid bot token: log error, don't crash
	- Rate limit (429): wait 1 sec, retry once
	- Network error: log, return False
	"""
	try:
		response = requests.post(url, json=payload, timeout=10)

		if response.status_code == 200:
			return True

		if response.status_code == 429 and retry:
			# Rate limited - wait and retry once
			retry_after = 1
			try:
				result = response.json()
				retry_after = result.get("parameters", {}).get("retry_after", 1)
			except Exception:
				pass
			time.sleep(min(retry_after, 5))
			return _make_request(url, payload, retry=False)

		# Log non-200 responses
		frappe.log_error(
			f"Telegram API error: {response.status_code} - {response.text[:200]}",
			"Telegram API Error",
		)
		return False

	except requests.exceptions.RequestException as e:
		frappe.log_error(f"Telegram network error: {str(e)}", "Telegram Network Error")
		return False


def _escape_markdown(text):
	"""Escape special characters for Telegram MarkdownV2 format."""
	if not text:
		return ""
	text = str(text)
	# Characters that need escaping in MarkdownV2
	special_chars = r"_*[]()~`>#+-=|{}.!"
	escaped = ""
	for char in text:
		if char in special_chars:
			escaped += "\\" + char
		else:
			escaped += char
	return escaped
