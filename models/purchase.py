# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from datetime import datetime, time
from dateutil.relativedelta import relativedelta

from markupsafe import escape, Markup
from pytz import timezone, UTC
from werkzeug.urls import url_encode

from odoo import api, fields, models, _
from odoo.osv import expression
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT, format_amount, format_date, formatLang, get_lang, groupby
from odoo.tools.float_utils import float_compare, float_is_zero, float_round
from odoo.exceptions import UserError, ValidationError


class PurchaseOrder(models.Model):
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin','purchase.order']
    _description = "Purchase Order"
    _rec_names_search = ['name', 'partner_ref']
    _order = 'priority desc, id desc'
    
    date_order_year = fields.Char(string='Year of Order', compute='_compute_date_order_year', store=True)

    def _compute_date_order_year(self):
        for order in self:
            if order.date_order:
                order.date_order_year = order.date_order.strftime('%Y')
            else:
                order.date_order_year = False
    
    current_date = fields.Char(string='Current Date', compute='_compute_current_date')

    def _compute_current_date(self):
        for record in self:
            record.current_date = fields.Date.today().strftime('%d %B %Y')