from odoo import api, models, fields, tools, _
from odoo.addons import decimal_precision as dp

class PrintLabelDo(models.TransientModel):
    _name = "print.label.do"
    _description = "Print Label For Delivery Order"

    picking_id = fields.Many2one('stock.picking', string='DO Number')
    page_from = fields.Char(string ='Page From')
    page_to = fields.Char(string ='Page to')
    product_moves = fields.One2many('print.label.do.line', 'label_id', 'Moves')

    @api.model
    def default_get(self, fields):
        product_moves = []
        res = super(PrintLabelDo, self).default_get(fields)
        picking = self.env['stock.picking'].browse(self.env.context.get('active_id'))
        res['picking_id'] = picking.id
        if picking:
            for move in picking.move_ids_without_package:
                product_moves.append((0, 0, {'product_id': move.product_id.id, 'quantity': move.product_uom_qty, 'move_id': move.id}))
        if 'product_moves' in fields:
            res.update({'product_moves': product_moves})
        return res

    def get_product(self):
        products = []
        for prod in self.product_moves:
            products.append({
                'product_id':prod.product_id.id,
                'product_name':prod.product_id.name,
                'default_code':prod.product_id.default_code,
                'qty':prod.quantity,
                'to_print':prod.to_print
            })
        return products

    def print_report(self):
        active_ids = self.env.context.get('active_ids', [])
        datas = {
            'picking_id': self.picking_id.id,
            'ids': active_ids,
            'model': 'stock.picking',
            'products':self.get_product(),
            'page_from': self.page_from,
            'page_to': self.page_to
        }
        return self.env.ref('agi_report.report_label_do').report_action([], data=datas)

class PrintLabelDoLine(models.TransientModel):
    _name = "print.label.do.line"
    _description = "Print Label For Delivery Order Line"

    product_id = fields.Many2one('product.product', string="Product", required=False)
    quantity = fields.Float("Quantity", digits=dp.get_precision('Product Unit of Measure'), required=False)
    label_id = fields.Many2one('print.label.do', string="Wizard")
    move_id = fields.Many2one('stock.move', "Move")
    to_print = fields.Boolean('To Print')