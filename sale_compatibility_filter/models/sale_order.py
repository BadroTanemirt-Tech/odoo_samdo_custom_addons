from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    compatible_product_ids = fields.Many2many(
        'product.product',
        string='Compatible Products',
        compute='_compute_compatible_products',
        help="Technical field to hold compatible products based on the selected car."
    )
    @api.depends('selected_customer_car_id')
    def _compute_compatible_products(self):
        for order in self:
            if not order.selected_customer_car_id:
                order.compatible_product_ids = False
                continue
            car = order.selected_customer_car_id
            search_domain = [
                ('brand_id', '=', car.brand_id.id),
                ('model_id', '=', car.model_id.id),
            ]
            if car.engine_id:
                search_domain.append(('engine_id', '=', car.engine_id.id))
            compatible_lines = self.env['product.compatibility'].search(search_domain)
            product_template_ids = compatible_lines.mapped('product_template_id').ids
            compatible_products = self.env['product.product'].search([
                ('product_tmpl_id', 'in', product_template_ids)
            ])
            order.compatible_product_ids = compatible_products