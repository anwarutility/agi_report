# -*- coding: utf-8 -*-
import logging

try:
    import requests
except ImportError:
    requests = None

from odoo import _, api, models

_logger = logging.getLogger(__name__)


class PurchaseRequestTelegramBot(models.Model):
    _inherit = "purchase.request.telegram.bot"

    @api.model
    def _process_updates(self, token, updates):
        non_callback_updates = []
        for update in updates:
            callback_query = update.get("callback_query")
            if callback_query:
                try:
                    self._handle_po_callback_query(token, callback_query)
                except Exception as e:
                    _logger.warning(
                        "Error processing PO callback_query %s: %s",
                        update.get("update_id"),
                        e,
                    )
            else:
                non_callback_updates.append(update)
        if non_callback_updates:
            super()._process_updates(token, non_callback_updates)

    @api.model
    def _handle_po_callback_query(self, token, callback_query):
        callback_id = callback_query.get("id")
        data = (callback_query.get("data") or "").strip()
        if not (
            data.startswith("po_approve:") or data.startswith("po_reject:")
        ):
            return

        action, po_id_str = data.split(":", 1)
        try:
            po_id = int(po_id_str)
        except ValueError:
            self._answer_callback_query(
                token, callback_id, "Data PO tidak valid.", show_alert=True
            )
            return

        message = callback_query.get("message") or {}
        chat_id = str(
            (message.get("chat") or {}).get("id")
            or (callback_query.get("from") or {}).get("id")
            or ""
        )
        message_id = message.get("message_id")
        original_text = message.get("text") or ""

        user = (
            self.env["res.users"]
            .sudo()
            .search(
                [("telegram_chat_id", "=", chat_id), ("active", "=", True)],
                limit=1,
            )
        )
        if not user or not self._is_user_po_approver(user):
            self._answer_callback_query(
                token,
                callback_id,
                "Anda tidak memiliki akses untuk approve PO ini.",
                show_alert=True,
            )
            return

        po = self.env["purchase.order"].with_user(user).browse(po_id).exists()
        if not po:
            self._answer_callback_query(
                token, callback_id, "Purchase Order tidak ditemukan.", show_alert=True
            )
            return

        if po.state != "to approve":
            status_msg = "PO %s sudah berstatus '%s'." % (po.name, po.state)
            self._answer_callback_query(
                token, callback_id, status_msg, show_alert=True
            )
            self._edit_message_clear_buttons(
                token,
                chat_id,
                message_id,
                "%s\n\nℹ️ %s" % (original_text, status_msg),
            )
            return

        if action == "po_approve":
            po.button_approve()
            po.message_post(
                body=_("PO approved via Telegram (@asistenodoo_bot) by %s")
                % user.display_name
            )
            reply_text = "PO %s berhasil di-approve!" % po.name
            new_text = "%s\n\n✅ APPROVED oleh %s" % (
                original_text,
                user.display_name,
            )
        else:
            po.button_cancel()
            po.message_post(
                body=_("PO rejected/cancelled via Telegram (@asistenodoo_bot) by %s")
                % user.display_name
            )
            reply_text = "PO %s telah di-reject / cancel." % po.name
            new_text = "%s\n\n❌ REJECTED oleh %s" % (
                original_text,
                user.display_name,
            )

        self._answer_callback_query(token, callback_id, reply_text)
        self._edit_message_clear_buttons(token, chat_id, message_id, new_text)

    @api.model
    def _is_user_po_approver(self, user):
        approver_login = (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param("agi_report.po_approver_login", default="anwarwijaya")
        )
        if approver_login and user.login == approver_login:
            return True
        return user.has_group("purchase.group_purchase_manager")

    @api.model
    def _answer_callback_query(self, token, callback_id, text, show_alert=False):
        if requests is None or not callback_id:
            return
        try:
            requests.post(
                "https://api.telegram.org/bot%s/answerCallbackQuery" % token,
                json={
                    "callback_query_id": callback_id,
                    "text": text,
                    "show_alert": show_alert,
                },
                timeout=5,
            )
        except Exception as e:
            _logger.warning("Telegram answerCallbackQuery failed: %s", e)

    @api.model
    def _edit_message_clear_buttons(self, token, chat_id, message_id, text):
        if requests is None or not chat_id or not message_id:
            return
        try:
            requests.post(
                "https://api.telegram.org/bot%s/editMessageText" % token,
                json={
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "text": text,
                    "reply_markup": {"inline_keyboard": []},
                },
                timeout=5,
            )
        except Exception as e:
            _logger.warning("Telegram editMessageText failed: %s", e)
