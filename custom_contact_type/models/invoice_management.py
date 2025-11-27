from odoo import models, fields, api, _
from odoo.exceptions import UserError

class InvoiceManagement(models.Model):
    _name = 'invoice.management'
    _description = 'Invoice Management'
    _order = 'quotation_date desc'
    
    name = fields.Char(string='Quotation Number', required=True, readonly=True, copy=False, default=lambda self: _('New'))
    quotation_number = fields.Char(string='Quotation N', readonly=True)
    lead_id = fields.Many2one('crm.lead', string='Opportunity', required=True)
    customer_name = fields.Char(string='Customer Name', required=True)
    mobile = fields.Char(string='Mobile')
    country_id = fields.Many2one('res.country', string='Country')
    street = fields.Char(string='Street')
    street2 = fields.Char(string='Street2')
    city = fields.Char(string='City')
    state_id = fields.Many2one('res.country.state', string='State')
    zip = fields.Char(string='ZIP')
    customer_address = fields.Text(string='Full Address', compute='_compute_customer_address')
    quotation_date = fields.Datetime(string='Quotation Date', required=True)
    car_brand_name = fields.Char(string='Car Brand')
    car_model_name = fields.Char(string='Car Model')
    car_chassis = fields.Char(string='Chassis')
    total_price = fields.Monetary(string='Total Price', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', string='Currency')
    attachment_id = fields.Many2one('ir.attachment', string='Proposal Attachment', required=True)
    show_reference_column = fields.Boolean(string='Show Reference', default=True)
    show_car_brand_column = fields.Boolean(string='Show Car Brand', default=False)
    show_car_model_column = fields.Boolean(string='Show Car Model', default=False)
    show_chassis_column = fields.Boolean(string='Show Chassis', default=False)
    
    @api.depends('street', 'street2', 'city', 'state_id', 'zip', 'country_id')
    def _compute_customer_address(self):
        for invoice in self:
            parts = [
                invoice.street,
                invoice.street2,
                invoice.city,
                invoice.state_id.name if invoice.state_id else '',
                invoice.zip,
                invoice.country_id.name if invoice.country_id else ''
            ]
            invoice.customer_address = ', '.join(part for part in parts if part)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'quotation_number' in vals and vals['quotation_number']:
                base_quotation_number = vals['quotation_number']

                # Check if there are existing invoices with the same base quotation number
                existing_invoices = self.search([
                    ('quotation_number', '=like', base_quotation_number + '%')
                ], order='name desc')

                if existing_invoices:
                    # Find the highest suffix number
                    max_suffix = 0
                    for invoice in existing_invoices:
                        if invoice.name == base_quotation_number:
                            # This is the first invoice without suffix
                            max_suffix = max(max_suffix, 0)
                        elif '/' in invoice.name:
                            # Extract suffix if exists
                            parts = invoice.name.split('/')
                            if len(parts) == 4:  # Format: YYYY/MM/NNNNNNN/SSSS
                                try:
                                    suffix = int(parts[3])
                                    max_suffix = max(max_suffix, suffix)
                                except ValueError:
                                    pass

                    # Generate new quotation number with incremented suffix
                    new_suffix = max_suffix + 1
                    vals['name'] = f"{base_quotation_number}/{new_suffix:04d}"
                else:
                    # First invoice with this quotation number
                    vals['name'] = base_quotation_number
            else:
                if vals.get('name', _('New')) == _('New'):
                    vals['name'] = self.env['ir.sequence'].next_by_code('invoice.management') or _('New')
        return super().create(vals_list)

    def action_preview_proposal(self):
        """Preview the proposal PDF"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.attachment_id.id}',
            'target': 'new',
        }

    def action_download_proposal(self):
        """Download the proposal PDF"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.attachment_id.id}?download=true',
            'target': 'self',
        }

    def action_show_address_details(self):
        """Show address details in a popup"""
        self.ensure_one()
        return {
            'name': _('Address Details'),
            'type': 'ir.actions.act_window',
            'res_model': 'invoice.management',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
            'views': [(False, 'form')],
            'context': {'show_address_only': True}
        }

    def action_show_car_details(self):
        """Show car details in a popup"""
        self.ensure_one()
        return {
            'name': _('Car Details'),
            'type': 'ir.actions.act_window',
            'res_model': 'invoice.management',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
            'views': [(False, 'form')],
            'context': {'show_car_only': True}
        }