from odoo import api, fields, models
from pytz import timezone
import datetime
import locale
from datetime import datetime

to_19_id = ('NOL', 'SATU', 'DUA', 'TIGA', 'EMPAT', 'LIMA', 'ENAM',
			'TUJUH', 'DELAPAN', 'SEMBILAN', 'SEPULUH', 'SEBELAS', 'DUA BELAS', 'TIGA BELAS',
			'EMPAT BELAS', 'LIMA BELAS', 'ENAM BELAS', 'TUJUH BELAS', 'DELAPAN BELAS', 'SEMBILAN BELAS')
tens_id = (
'DUA PULUH', 'TIGA PULUH', 'EMPAT PULUH', 'LIMA PULUH', 'ENAM PULUH', 'TUJUH PULUH', 'DELAPAN PULUH', 'SEMBILAN PULUH')
denom_id = ('', 'RIBU', 'JUTA', 'MILIAR', 'TRILIUN')


def _convert_nn_id(val):
	""" convert a value < 100 to French
    """
	if val < 20:
		return to_19_id[val]
	for (dcap, dval) in ((k, 20 + (10 * v)) for (v, k) in enumerate(tens_id)):
		if dval + 10 > val:
			if val % 10:
				return dcap + ' ' + to_19_id[val % 10]
			return dcap


def _convert_nnn_id(val):
	""" convert a value < 1000 to french

        special cased because it is the level that kicks
        off the < 100 special case.  The rest are more general.  This also allows you to
        get strings in the form of 'forty-five hundred' if called directly.
    """
	word = ''
	(mod, rem) = (val % 100, val // 100)
	if rem == 1:
		word = 'SERATUS'
		if mod > 0:
			word = word + ' '
	elif rem > 1:
		word = to_19_id[rem] + ' RATUS'
		if mod > 0:
			word = word + ' '
	if mod > 0:
		word = word + _convert_nn_id(mod)
	return word


def indo_number(val):
	if val < 100:
		return _convert_nn_id(val)
	if val < 1000:
		return _convert_nnn_id(val)
	for (didx, dval) in ((v - 1, 1000 ** v) for v in range(len(denom_id))):
		if dval > val:
			mod = 1000 ** didx
			l = val // mod
			r = val - (l * mod)
			ret = _convert_nnn_id(l) + ' ' + denom_id[didx]
			if r > 0:
				ret = ret + ' ' + indo_number(r)
			return ret


def amount_to_text_id(numbers):
	number = '%.2f' % numbers
	list = str(number).split('.')
	start_word = indo_number(int(list[0]))
	end_word = indo_number(int(list[1]))
	cents_number = int(list[1])
	cents_name = (cents_number > 1) and 'Cents' or 'Cent'

	return ' '.join(filter(None, [start_word, end_word and 'RUPIAH']))

penerima = [
	('kuasa', 'Kuasa Pengguna Anggaran'),
	('bendahara', 'Bendahara Pengeluaran'),
	('pejabat', 'Pejabat Pembuat Komitmen')
]

class SaleOrder(models.Model):
	_inherit = 'sale.order'

	@api.depends('amount_total')
	def _amount_in_words(self):
		for rec in self:
			rec.amount_to_text = amount_to_text_id(rec.amount_total)

	amount_to_text = fields.Text(string='In Words', store=True, readonly=True, compute='_amount_in_words')
	tanggal_print = fields.Date(string='Tanggal Print')
	opsi_penerima = fields.Selection(selection=penerima, string='Penerima')

	#=============== START Edit by IT

	locale.setlocale(locale.LC_TIME, 'id_ID.UTF-8')

	context = {
    'timestamp': datetime.now()
	}
	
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
    
	year_only = fields.Char(string='Year', compute='_compute_year_only', store=True, readonly=True)
	
	def _compute_year_only(self):
		for order in self:
			if order.date_order:
				# Convert date_order to Indonesian timezone (WIB)
				wib_tz = timezone('Asia/Jakarta')
				date_order_wib = order.date_order.astimezone(wib_tz)
				order.year_only = str(date_order_wib.year)
			else:
				order.year_only = ''
				
    #=============== END
	
	