import logging
from odoo import models, fields, api
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)

class VendorListNames(models.Model):
    _name = 'vendor.list.names'
    _description = 'Vendor List Names'
    _order = 'sequence, company_name, name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'complete_name'

    complete_name = fields.Char(string='Complete Name',compute='_compute_complete_name',store=True,readonly=True)

    @api.depends('company_name', 'name')
    def _compute_complete_name(self):
        """Computes the complete name by combining company and vendor name."""
        _logger.info("🟢 Recomputing complete_name for %d records.", len(self))
        for record in self:
            company = record.company_name or ''
            vendor = record.name or ''            
            _logger.info(f"  - Record ID {record.id}: Company='{company}', Vendor='{vendor}'")
            name_parts = []
            if company.strip():
                name_parts.append(company.strip())
            if vendor.strip():
                name_parts.append(vendor.strip())            
            display_name = " - ".join(name_parts)            
            if not display_name.strip():
                display_name = f"Vendor-{record.id}"            
            record.complete_name = display_name
            _logger.info(f"  ✅ Result for ID {record.id}: '{display_name}'")            
    
    sequence = fields.Integer(string='Sequence',default=1,help="Gives the sequence order when displaying a list of vendors.",index=True)
    name = fields.Char(string='Vendor Name',copy=False,index=True,store=True,tracking=True)
    company_name = fields.Char(string='Company Name',index=True,store=True,tracking=True)
    brand_dealing = fields.Char(string='Brand Dealing',tracking=True)
    contact = fields.Char(string='Contact',store=True,tracking=True)
    whatsapp = fields.Char(string='WhatsApp',store=True,tracking=True)
    email = fields.Char(string='Email',store=True,tracking=True)
    wechat = fields.Char(string='WeChat',store=True,tracking=True)
    location = fields.Char(string='Location',store=True,tracking=True)
    vendor_type = fields.Selection([('dealer', 'Dealer'),('shops', 'Shops'),('import', 'Import')],string='Type',store=True,tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        """Create vendors with automatic sequence assignment"""
        for vals in vals_list:
            if 'name' in vals and vals.get('name'):
                if isinstance(vals['name'], str):
                    vals['name'] = vals['name'].strip()
                else:
                    vals['name'] = str(vals['name']).strip()
            if 'sequence' not in vals or not vals.get('sequence'):
                last = self.search([], order='sequence desc', limit=1)
                vals['sequence'] = last.sequence + 1 if last else 1        
        _logger.info(f"Creating {len(vals_list)} vendors")
        return super().create(vals_list)

    def write(self, vals):
        """Handle write operations with data cleaning"""
        if 'name' in vals and vals.get('name'):
            if isinstance(vals['name'], str):
                vals['name'] = vals['name'].strip()
            else:
                vals['name'] = str(vals['name']).strip()        
        string_fields = ['company_name', 'brand_dealing', 'contact', 'whatsapp', 'email', 'wechat', 'location']
        for field in string_fields:
            if field in vals and vals.get(field):
                if isinstance(vals[field], str):
                    vals[field] = vals[field].strip()
                elif vals[field] is not None:
                    try:
                        vals[field] = str(vals[field]).strip()
                    except:
                        vals[field] = ''                        
        return super().write(vals)

    def unlink(self):
        """Handle vendor deletion and sequence reordering"""
        _logger.info(f"Deleting {len(self)} vendors")
        result = super().unlink()
        self._reorder_sequences()
        return result

    @api.model
    def _reorder_sequences(self):
        """Reorder all sequences sequentially"""
        vendors = self.search([], order='id')
        for index, vendor in enumerate(vendors, 1):
            if vendor.sequence != index:
                vendor.sequence = index
        _logger.info(f"Reordered sequences for {len(vendors)} vendors")

    @api.model
    def get_next_available_sequence(self):
        """Get the next available sequence number"""
        all_sequences = self.search([]).mapped('sequence')
        if not all_sequences:
            return 1        
        max_sequence = max(all_sequences)
        for i in range(1, max_sequence + 2):
            if i not in all_sequences:
                return i
        return max_sequence + 1

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None):
        if args is None:
            args = []
        domain = args + ['|', ('company_name', operator, name), ('name', operator, name)]
        return super()._name_search(name, domain, operator, limit, name_get_uid)