from odoo import models, fields

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    custom_tag_ids = fields.Many2many(
        comodel_name='purchase.order.custom.tag',
        relation='purchase_order_custom_tag_rel',
        column1='purchase_order_id',
        column2='tag_id',
        string='Tags',
        help="Select or create tags for this purchase order."
    )