# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class LabelDoReport(models.AbstractModel):
    _name = 'report.agi_report.print_label_do'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['stock.picking'].browse(data['picking_id'])
        return {
            'doc_ids': docs.ids,
            'doc_model': 'stock.picking',
            'docs': docs,
            'data': data,
        }
