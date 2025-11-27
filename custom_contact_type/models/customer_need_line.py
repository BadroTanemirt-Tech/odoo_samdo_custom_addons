from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)

class CustomerNeedLine(models.Model):
    _name = 'customer.need.line'
    _description = 'Customer Need Line'
    _order = 'sequence, id'

    sequence = fields.Integer(string='N',readonly=True)
    lead_id = fields.Many2one('crm.lead', string='Lead', required=True, ondelete='cascade')
    car_id = fields.Many2one('customer.car', string='Car',domain="[('partner_id', '=', parent.partner_id)]",required=True)
    car_brand_name = fields.Char(string='Car Brand',related='car_id.brand_id.name',readonly=False,store=True)
    car_model_name = fields.Char(string='Car Model', related='car_id.model_id.name',readonly=False,store=True)
    spare_name_id = fields.Many2one('spare.part.master.name.v2', string='Spare Name')  
    spare_name = fields.Char(string='Spare Name (text)',related='spare_name_id.name')
    reference = fields.Char(string='Reference')
    quantity = fields.Float(string='Quantity', default=1.0)
    epc = fields.Char(string='EPC')
    currency_id = fields.Many2one(related='lead_id.company_currency', string='Currency')
    cost = fields.Monetary(string='Cost', currency_field='currency_id')
    price = fields.Monetary(string='Price', currency_field='currency_id')
    nature_of_the_part = fields.Selection([('org', 'ORG'),('org_w/p', 'ORG W/P'),('oem', 'OEM'),('aftermarket', 'Aftermarket'),('used_parts', 'Used Parts')],string='Nature of the Part',help="How this contact was acquired.")
    proposed_price = fields.Monetary(string='Proposed Price', currency_field='currency_id')
    supplier = fields.Char(string='Supplier')
    vendor_company_id = fields.Many2one(
        'vendor.list.names',
        string='Vendor',
        ondelete='set null'
    )
    description = fields.Text(string='Description')
    last_update = fields.Datetime(string='Last Update', readonly=True, default=fields.Datetime.now)
    old_spare_name_id = fields.Many2one('spare.part.master.name', string='Old Spare Name (Migration)', readonly=True)
    
    @api.onchange('vendor_company_id')
    def _onchange_vendor_company_id(self):
        if self.vendor_company_id:
            self.supplier = self.vendor_company_id.complete_name
        else:
            self.supplier = False

    @api.constrains('cost', 'price', 'spare_name_id', 'nature_of_the_part', 'vendor_company_id')
    def _check_spare_details_on_pricing(self):
        """
        Ensures that if either cost or price is entered, then all other related
        pricing and spare part fields are also required.
        """
        for line in self:
            if line.cost > 0 or line.price > 0:
                required_fields = {
                    'spare_name_id': "The 'Spare Name' is required.",
                    'nature_of_the_part': "The 'Nature of the Part' is required.",
                    'vendor_company_id': "The 'Company/Vendor' is required.",
                    'cost': "The 'Cost' is required if you enter a Price.",
                    'price': "The 'Price' is required if you enter a Cost."
                }                
                error_messages = []
                for field_name, message in required_fields.items():
                    if not getattr(line, field_name) or (isinstance(getattr(line, field_name), (int, float)) and getattr(line, field_name) <= 0):
                        error_messages.append(message)                
                if error_messages:
                    raise ValidationError(_("Please complete all required fields for this line:\n- %s") % "\n- ".join(error_messages))   

    @api.model
    def _migrate_spare_names_to_v2(self):
        _logger.info("Start migrating spare parts names from V1 to V2...")        
        old_records = self.search([('old_spare_name_id', '!=', False), ('spare_name_id', '=', False)])        
        migrated_count = 0
        failed_count = 0        
        for record in old_records:
            try:
                old_name = record.old_spare_name_id.name                
                v2_name = self.env['spare.part.master.name.v2'].search([('name', '=', old_name)], limit=1)
                if not v2_name:
                    v2_name = self.env['spare.part.master.name.v2'].create({'name': old_name})
                    _logger.info(f"A new name was created in V2 : {old_name}")                
                record.spare_name_id = v2_name.id
                migrated_count += 1                
            except Exception as e:
                _logger.error(f"Failed to migrate record {record.id}: {str(e)}")
                failed_count += 1
        _logger.info(f"Migration completed. {migrated_count} records migrated, {failed_count} records failed.")
        return {'migrated': migrated_count, 'failed': failed_count}
        
    def write(self, vals):
        if vals:
            vals['last_update'] = fields.Datetime.now()
        return super(CustomerNeedLine, self).write(vals)

    def action_open_car_details(self):
        """
        This method opens a wizard to show the details of the selected car.
        """
        self.ensure_one()
        if not self.car_id:
            raise UserError(_("Please select a car first to see its details."))
        wizard = self.env['crm.car.details.wizard'].create({
            'car_id': self.car_id.id,
        })
        return {
            'name': _('Car Details'),
            'type': 'ir.actions.act_window',
            'res_model': 'crm.car.details.wizard',
            'view_mode': 'form',
            'target': 'new',
            'res_id': wizard.id,
            'context': {
                'default_car_id': self.car_id.id,
            }
        }
    
    @api.onchange('lead_id')
    def _onchange_lead_id_compute_sequence(self):
        if self.lead_id and not self.id:
            existing_lines = self.search([('lead_id', '=', self.lead_id.id)])
            max_sequence = max(existing_lines.mapped('sequence') or [0])
            self.sequence = max_sequence + 1

    def action_duplicate_line(self):
        self.ensure_one()
        new_vals = {
            'lead_id': self.lead_id.id,
            'car_id': self.car_id.id,
            'car_brand_name': self.car_brand_name,
            'car_model_name': self.car_model_name,
            'spare_name_id': self.spare_name_id.id if self.spare_name_id else False,
            'reference': self.reference,
            'quantity': self.quantity,
            'epc': self.epc,
            'cost': self.cost,
            'price': self.price,
            'nature_of_the_part': self.nature_of_the_part,
            'proposed_price': self.proposed_price,
            'supplier': self.supplier,
            'vendor_company_id': self.vendor_company_id.id if self.vendor_company_id else False,
            'description': self.description,
        }
        return self.create(new_vals)

    @api.model_create_multi
    def create(self, vals_list):
        leads_to_update = {}
        for vals in vals_list:
            lead_id = vals.get('lead_id')
            if lead_id:
                if lead_id not in leads_to_update:
                    lead = self.env['crm.lead'].browse(lead_id)
                    leads_to_update[lead_id] = {
                        'lead': lead,
                        'current_seq': lead.last_need_sequence or 0
                    }
                new_sequence = leads_to_update[lead_id]['current_seq'] + 1
                vals['sequence'] = new_sequence
                leads_to_update[lead_id]['current_seq'] = new_sequence
        new_lines = super(CustomerNeedLine, self).create(vals_list)
        for lead_id, data in leads_to_update.items():
            data['lead'].write({'last_need_sequence': data['current_seq']})
        return new_lines
        
    def unlink(self):
        leads_to_resequence = self.mapped('lead_id')
        res = super().unlink()
        if leads_to_resequence:
            leads_to_resequence._resequence_customer_needs()
        return res  