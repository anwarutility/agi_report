# -*- coding: utf-8 -*-
import logging

try:
    import requests
except ImportError:
    requests = None

from odoo import _, api, models
from odoo.exceptions import UserError
from odoo.tools import format_amount

_logger = logging.getLogger(__name__)

DEFAULT_PO_APPROVER_LOGIN = "anwarwijaya"


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def _get_po_approver_login(self):
        return (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param(
                "agi_report.po_approver_login",
                default=DEFAULT_PO_APPROVER_LOGIN,
            )
        )

    def _approval_allowed(self):
        self.ensure_one()
        approver_login = self._get_po_approver_login()
        if approver_login:
            return self.env.user.login == approver_login
        return super()._approval_allowed()

    def button_approve(self, force=False):
        approver_login = self._get_po_approver_login()
        if (
            not force
            and approver_login
            and self.env.user.login != approver_login
        ):
            raise UserError(
                _(
                    "Hanya Manager SCM (%s) yang berhak melakukan approval "
                    "Purchase Order ini."
                )
                % approver_login
            )
        return super().button_approve(force=force)

    def write(self, vals):
        prev_state = {rec.id: rec.state for rec in self}
        res = super().write(vals)
        if vals.get("state") == "to approve":
            for rec in self:
                if prev_state.get(rec.id) != "to approve":
                    rec._notify_telegram_po_approval()
        return res

    def _get_telegram_bot_token(self):
        return (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param("purchase_request_telegram_notify.bot_token", default="")
        )

    def _resolve_po_approver_recipients(self):
        self.ensure_one()
        approver_login = (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param(
                "agi_report.po_approver_login",
                default=DEFAULT_PO_APPROVER_LOGIN,
            )
        )
        users_model = self.env["res.users"].sudo()
        if approver_login:
            approver = users_model.search(
                [("login", "=", approver_login), ("active", "=", True)],
                limit=1,
            )
            if approver:
                return approver

        manager_group = self.env.ref(
            "purchase.group_purchase_manager", raise_if_not_found=False
        )
        if manager_group:
            managers = manager_group.users.filtered(
                lambda u: u.active and u.telegram_chat_id
            )
            if managers:
                return managers
        return users_model

    @api.model
    def _escape_html(self, text):
        return (
            (text or "")
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    def _build_po_approval_telegram_message(self):
        self.ensure_one()
        total_str = format_amount(self.env, self.amount_total, self.currency_id)
        item_lines = []
        product_lines = self.order_line.filtered(lambda l: not l.display_type)
        for line in product_lines[:5]:
            product_name = (
                line.product_id.display_name
                if line.product_id
                else (line.name or "-").splitlines()[0]
            )
            qty_str = (
                "%g" % line.product_qty
                if line.product_qty == int(line.product_qty)
                else "%.2f" % line.product_qty
            )
            uom_str = self._escape_html(line.product_uom.name or "")
            price_unit_str = format_amount(
                self.env, line.price_unit, self.currency_id
            )
            subtotal_str = format_amount(
                self.env, line.price_subtotal, self.currency_id
            )
            item_lines.append(
                "• %s\n  Qty: %s %s × %s = %s"
                % (
                    self._escape_html(product_name),
                    qty_str,
                    uom_str,
                    self._escape_html(price_unit_str),
                    self._escape_html(subtotal_str),
                )
            )
        if len(product_lines) > 5:
            item_lines.append("... +%s item lainnya" % (len(product_lines) - 5))

        items_block = "\n".join(item_lines) if item_lines else "-"
        date_str = (
            self.date_order.strftime("%d/%m/%Y %H:%M")
            if self.date_order
            else "-"
        )
        return (
            "<b>🔔 PO Needs Approval</b>\n\n"
            "<b>No. PO:</b> %(name)s\n"
            "<b>Vendor:</b> %(vendor)s\n"
            "<b>Total:</b> %(total)s\n"
            "<b>Purchasing:</b> %(buyer)s\n"
            "<b>Tanggal:</b> %(date)s\n\n"
            "<b>Items (%(count)s):</b>\n%(items)s"
        ) % {
            "name": self._escape_html(self.name),
            "vendor": self._escape_html(self.partner_id.display_name),
            "total": self._escape_html(total_str),
            "buyer": self._escape_html(self.user_id.display_name or "-"),
            "date": date_str,
            "count": len(product_lines),
            "items": items_block,
        }

    def _build_po_approval_reply_markup(self):
        self.ensure_one()
        return {
            "inline_keyboard": [
                [
                    {
                        "text": "✅ Approve PO",
                        "callback_data": "po_approve:%s" % self.id,
                    },
                    {
                        "text": "❌ Reject / Cancel",
                        "callback_data": "po_reject:%s" % self.id,
                    },
                ]
            ]
        }

    def _notify_telegram_po_approval(self):
        self.ensure_one()
        rec = self.sudo()
        token = rec._get_telegram_bot_token()
        if not token:
            _logger.info(
                "Bot token not configured, skipping PO approval notification for %s",
                rec.name,
            )
            return

        recipients = rec._resolve_po_approver_recipients()
        if not recipients:
            rec.message_post(
                body=_(
                    "No Manager SCM / Purchase Manager found for PO approval "
                    "Telegram notification."
                )
            )
            return

        message = rec._build_po_approval_telegram_message()
        reply_markup = rec._build_po_approval_reply_markup()

        for user in recipients:
            if not user.telegram_chat_id:
                rec.message_post(
                    body=_(
                        "User %s has no Telegram Chat ID registered, "
                        "PO approval notification not sent."
                    )
                    % user.display_name
                )
                continue
            rec._send_telegram_po_message(
                user.telegram_chat_id, message, reply_markup, token
            )

    def _send_telegram_po_message(self, chat_id, message, reply_markup, token):
        if requests is None:
            _logger.warning("requests library not available, cannot send Telegram")
            return
        try:
            url = "https://api.telegram.org/bot%s/sendMessage" % token
            resp = requests.post(
                url,
                json={
                    "chat_id": chat_id,
                    "text": message,
                    "parse_mode": "HTML",
                    "reply_markup": reply_markup,
                },
                timeout=10,
            )
            if resp.status_code != 200:
                _logger.warning(
                    "Telegram API returned %s: %s",
                    resp.status_code,
                    resp.text[:200],
                )
                self.message_post(
                    body=_("Telegram PO notification failed: API error %s")
                    % resp.status_code
                )
        except Exception as e:
            _logger.warning("Telegram PO send failed: %s", e)
            self.message_post(
                body=_("Telegram PO notification failed: %s") % e
            )
