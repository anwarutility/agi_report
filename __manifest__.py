# -*- coding: utf-8 -*-
{
    'name': "AGI Report",
    'author': "Legian Wahyu P ",
    'category': 'custom report',
    'version': '0.1',
    'depends': [
        'base',
        'account',
        'sale',
        'stock',
        'web',
    ],
    'data': [
        'security/ir.model.access.csv',
        'report/kwitansi.xml',
        'report/kwitansi_all_in.xml',
        'report/cetak_so.xml',
        'report/cetak_po.xml',
        'report/surat_jalan_do.xml',
        'report/label_do.xml',
        'report/jurnal_entries.xml',
        'wizard/print_label_do_view.xml',
        'views/sale_order_view.xml',
        'views/stock_view.xml',
        'views/safetiness.xml',
    ],
}
