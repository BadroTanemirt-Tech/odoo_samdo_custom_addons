from odoo import models, fields, api, _

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'
    product_internal_reference = fields.Char(
        string='Reference',
        help="Search product by Internal Reference or Barcode. Product's actual reference will be shown after selection."
    )
    @api.onchange('product_id')
    def _onchange_product_id_update_reference(self):
        if self.product_id:
            self.product_internal_reference = self.product_id.default_code or ''
    @api.onchange('product_internal_reference')
    def _onchange_product_internal_reference_find_product(self):
        if not self.product_internal_reference:
            return
        search_term = self.product_internal_reference.strip()
        if not search_term:
            return
        Product = self.env['product.product']
        products_found = Product.search([
            '|',
            ('default_code', '=', search_term),
            ('barcode', '=', search_term)
        ], limit=2)

        if len(products_found) == 1:
            self._apply_found_product(products_found)
            return
        products_found_ilike = Product.search([
            '|',
            ('default_code', 'ilike', search_term + '%'),
            ('barcode', 'ilike', search_term + '%')
        ], limit=6)
        if len(products_found_ilike) == 1:
            self._apply_found_product(products_found_ilike[0])
        elif len(products_found_ilike) > 1:
            return self._get_multiple_products_warning(products_found_ilike, search_term)
        else:
            return {
                'warning': {
                    'title': _('Product Not Found'),
                    'message': _("No product found with reference or barcode matching '%s'.") % search_term
                }
            }
    def _apply_found_product(self, product):
        self.product_id = product
        if product.default_code and self.product_internal_reference != product.default_code:
            self.product_internal_reference = product.default_code
        elif not product.default_code:
            self.product_internal_reference = ''
    def _get_multiple_products_warning(self, products, search_term):
        product_list_strings = []
        for p in products[:5]:
            code = p.default_code or _('No Code')
            product_list_strings.append(f"- {p.display_name} ({code})")
        if len(products) > 5:
            product_list_strings.append(_('... and more.'))
        return {
            'warning': {
                'title': _('Multiple Products Found'),
                'message': _(
                    "Multiple products match '%(term)s':\n%(list)s\n\n"
                    "Please be more specific, or select the product manually from the Product field."
                ) % {'term': search_term, 'list': "\n".join(product_list_strings)}
            }
        }
    def _prepare_stock_move_vals(self, picking, price_unit, product_uom_qty, product_uom):
        vals = super()._prepare_stock_move_vals(picking, price_unit, product_uom_qty, product_uom)
        if self.product_internal_reference:
            vals['product_internal_reference'] = self.product_internal_reference   
        return vals