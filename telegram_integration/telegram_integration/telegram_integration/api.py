"""Telegram Integration API.

Provides:
- send_message(): Send a text message to a chat via Telegram Bot API
- send_alert(): Send an alert for a document event (used by steel_fabrication)
- dispatch_rules(): Check all Alert Rules against a document change
"""

import frappe
from frappe import _
from frappe.utils import now_datetime
import requests
import json


TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


@frappe.whitelist()
def send_message(message, chat_id=None, parse_mode="HTML"):
	"""Send a message via Telegram Bot API.

	Args:
		message: Text message (HTML or plain)
		chat_id: Target chat ID. Uses default from settings if None.
		parse_mode: HTML or Markdown

	Returns:
		dict with status and message_id
	"""
	settings = frappe.get_single("Telegram Settings")
	if not settings.enabled:
		return {"status": "disabled"}

	token = settings.get_password("bot_token")
	if not token:
		frappe.log_error("Telegram bot token not configured", "Telegram Integration")
		return {"status": "error", "error": "No bot token"}

	target_chat = chat_id or settings.default_chat_id
	if not target_chat:
		return {"status": "error", "error": "No chat ID"}

	try:
		response = requests.post(
			TELEGRAM_API.format(token=token),
			json={
				"chat_id": target_chat,
				"text": message,
				"parse_mode": parse_mode,
			},
			timeout=10,
		)
		result = response.json()

		# Log the message
		_log_message(
			event_type="manual",
			message=message,
			recipients=target_chat,
			status="Sent" if result.get("ok") else "Failed",
			error=json.dumps(result) if not result.get("ok") else None,
		)

		if result.get("ok"):
			return {"status": "sent", "message_id": result["result"]["message_id"]}
		else:
			return {"status": "error", "error": result.get("description")}

	except Exception as e:
		_log_message(
			event_type="manual",
			message=message,
			recipients=target_chat,
			status="Failed",
			error=str(e),
		)
		frappe.log_error(str(e), "Telegram Send Error")
		return {"status": "error", "error": str(e)}


def send_alert(event_type, message, document_type=None, document_name=None, chat_id=None):
	"""Send an alert message (called internally by steel_fabrication).

	Args:
		event_type: Alert type identifier (e.g. "cp_completed", "jc_waste_high")
		message: Formatted message text
		document_type: Related DocType name
		document_name: Related document name
		chat_id: Override chat ID
	"""
	result = send_message(message, chat_id=chat_id)

	_log_message(
		event_type=event_type,
		document_type=document_type,
		document_name=document_name,
		message=message,
		recipients=chat_id,
		status="Sent" if result.get("status") == "sent" else "Failed",
		error=result.get("error"),
	)

	return result


def dispatch_rules(doc, method):
	"""Check all active Alert Rules against a document change.

	Called from doc_events hooks. For each matching rule, renders
	the Jinja template and sends the message.
	"""
	if not frappe.db.exists("DocType", "Telegram Alert Rule"):
		return

	settings = frappe.get_single("Telegram Settings")
	if not settings.enabled:
		return

	rules = frappe.get_all(
		"Telegram Alert Rule",
		filters={
			"enabled": 1,
			"document_type": doc.doctype,
		},
		fields=["name", "trigger_field", "trigger_value", "condition", "message_template"],
	)

	for rule in rules:
		if _rule_matches(doc, rule):
			message = _render_template(rule.message_template, doc)
			recipients = _get_rule_recipients(rule.name)

			for chat_id in recipients:
				frappe.enqueue(
					send_alert,
					event_type=rule.name,
					message=message,
					document_type=doc.doctype,
					document_name=doc.name,
					chat_id=chat_id,
					queue="short",
				)


def _rule_matches(doc, rule):
	"""Check if a document change matches a rule's trigger."""
	if rule.trigger_field and rule.trigger_value:
		current_value = str(doc.get(rule.trigger_field) or "")
		if current_value != str(rule.trigger_value):
			return False

	if rule.condition:
		try:
			return frappe.safe_eval(rule.condition, {"doc": doc, "frappe": frappe})
		except Exception:
			return False

	return True


def _render_template(template, doc):
	"""Render a Jinja template with document context."""
	try:
		return frappe.render_template(template, {"doc": doc, "frappe": frappe})
	except Exception as e:
		return f"[Template error: {e}]\n\nDoc: {doc.name}"


def _get_rule_recipients(rule_name):
	"""Get chat IDs for a rule's recipients."""
	settings = frappe.get_single("Telegram Settings")
	recipients = frappe.get_all(
		"Telegram Alert Rule Recipient",
		filters={"parent": rule_name},
		fields=["user", "chat_id"],
	)

	chat_ids = set()
	for r in recipients:
		if r.chat_id:
			chat_ids.add(r.chat_id)
		elif r.user:
			# Try to get user's telegram chat ID (could be a custom field on User)
			user_chat = frappe.db.get_value("User", r.user, "telegram_chat_id")
			if user_chat:
				chat_ids.add(user_chat)

	# Fallback to default chat
	if not chat_ids and settings.default_chat_id:
		chat_ids.add(settings.default_chat_id)

	return list(chat_ids)


def _log_message(event_type="", message="", recipients="", status="", error=None,
				 document_type=None, document_name=None):
	"""Create a Telegram Message Log entry."""
	try:
		log = frappe.new_doc("Telegram Message Log")
		log.event_type = event_type
		log.message = message
		log.recipients = str(recipients)
		log.status = status
		log.error = error
		log.document_type = document_type
		log.document_name = document_name
		log.flags.ignore_permissions = True
		log.insert()
	except Exception:
		pass  # Don't fail the main operation if logging fails
