from odoo import api, models, fields

class StockMove(models.Model):
    _inherit = 'stock.move'
    product_internal_reference = fields.Char(
        string='Reference Product',
        help="Internal reference from the purchase order line."
    )
    @api.onchange('product_id')
    def _onchange_product_id_update_reference(self):
        if self.product_id:
            self.product_internal_reference = self.product_id.default_code or ''
        else:
            self.product_internal_reference = ''