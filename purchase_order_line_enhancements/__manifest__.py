{
    'name': 'Purchase Order Line Enhancements',
    'version': '18.0.1.0',
    'summary': "Adds 'Reference' and 'Tags' fields to Purchase Order Lines.",
    'category': 'Purchases',
    'author': 'Badreddine',
    'depends': ['purchase', 'product', 'stock', 'purchase_stock','sale_order_product_reference'],
    'data': [
        'security/ir.model.access.csv',
        'views/purchase_order_views.xml',
        'views/stock_picking_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}