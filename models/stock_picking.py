from odoo import models, fields, api

class StockPicking(models.Model):
	_inherit = 'stock.picking'

	@api.model
	def _get_sales(self):
		if self.origin:
			obj_sales = self.env['sale.order'].search([('name', '=', self.origin)])
			for sale in obj_sales:
				self.sales_person = sale.user_id.id
				self.costumer_reference = sale.client_order_ref

	sales_person = fields.Many2one(comodel_name='res.users', compute='_get_sales', string='Sales Person')
	costumer_reference = fields.Char(compute='_get_sales', string='Costumer Reference')
	# pengiriman = fields.Char(string='Kurir')
	# karton = fields.Char(string='karton')
	# tanggal_kedatangan = fields.Date(string='Tanggal Kedatangan/Pengiriman')
	safetiness = fields.Selection([
        ('insurance', 'Asuransi'),
        ('wooden_packing', 'Packing Kayu'),
		('both_insurance_wood_packing', 'Asuransi dan Packing Kayu'),
        ('none', 'Tidak Ada')
    ], string='Asuransi/Packing Kayu', default='none')