import base64
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class CrmProposalWizard(models.TransientModel):
    _name = 'crm.proposal.wizard'
    _description = 'CRM Proposal Wizard'

    lead_id = fields.Many2one('crm.lead', string='Opportunity', required=True)
    customer_name = fields.Char(string='Customer Name')
    customer_phone = fields.Char(string='Customer Phone Number', readonly=True)
    street = fields.Char(string='Street')
    city = fields.Char(string='City')
    state_id = fields.Many2one('res.country.state', string='State')
    zip = fields.Char(string='ZIP')
    country_id = fields.Many2one('res.country', string='Country')
    customer_address = fields.Text(string='Customer Address', compute='_compute_customer_address', store=False)
    invoice_date = fields.Datetime(string='Invoice Date', default=fields.Datetime.now, readonly=True)
    quotation_number = fields.Char(string='Quotation Number', compute='_compute_quotation_number', store=False)
    show_car_details = fields.Boolean(string='Show Car Details', compute='_compute_show_car_details', store=False)
    car_brand_name = fields.Char(string='Car Brand', compute='_compute_car_info', store=False)
    car_model_name = fields.Char(string='Car Model', compute='_compute_car_info', store=False)
    car_chassis = fields.Char(string='Chassis', compute='_compute_car_info', store=False)
    selected_line_ids = fields.Many2many(
        'customer.need.line',
        string='Selected Lines',
        help="Select the lines to include in this proposal."
    )
    is_first_proposal = fields.Boolean(string='Is First Proposal', default=False)
    show_reference_column = fields.Boolean(string='Show Reference', default=True)
    show_car_brand_column = fields.Boolean(string='Show Car Brand', default=True)
    show_car_model_column = fields.Boolean(string='Show Car Model', default=True)
    show_chassis_column = fields.Boolean(string='Show Chassis', default=True)
    partner_custom_type = fields.Selection(
        related='lead_id.partner_id.partner_custom_type',
        readonly=True,
        string="Partner Custom Type"
    )
    is_company_type = fields.Boolean(string='Is Company Type', compute='_compute_is_company_type', store=True)
    is_person_type = fields.Boolean(string='Is Person Type', compute='_compute_is_person_type', store=True)
    
    customer_name_label = fields.Char(string='Customer Name Label', compute='_compute_customer_name_label', store=False)

    @api.model
    def default_get(self, fields):
        res = super(CrmProposalWizard, self).default_get(fields)
        if self.env.context.get('is_first_proposal'):
            res['is_first_proposal'] = True

        res['show_reference_column'] = True
        res['show_car_brand_column'] = True
        res['show_car_model_column'] = True
        res['show_chassis_column'] = True
        return res

    def _validate_uae_state(self):
        """Validate State is filled when Country is UAE - called before generating PDF"""
        self.ensure_one()
        if self.country_id and self.country_id.name == 'United Arab Emirates':
            if not self.state_id:
                raise ValidationError(_('State is required when the country is United Arab Emirates.'))

    def _check_preconditions(self):
        """ Helper method to check if a proposal can be generated. """
        self.ensure_one()
        if not self.selected_line_ids:
            raise UserError(_("You must select at least one customer need line to include in the proposal."))
        
        # Validate UAE State requirement
        self._validate_uae_state()

    def _create_proposal_attachment(self, pdf_content, file_name):
        """Create attachment and link to lead"""
        attachment = self.env['ir.attachment'].create({
            'name': file_name,
            'type': 'binary',
            'datas': base64.b64encode(pdf_content),
            'res_model': 'crm.lead',
            'res_id': self.lead_id.id,
            'mimetype': 'application/pdf'
        })
        
        # Update lead with attachment references
        update_vals = {
            'last_proposal_attachment_id': attachment.id,
            'proposal_generated_count': self.lead_id.proposal_generated_count + 1
        }
        
        if self.is_first_proposal and not self.lead_id.first_proposal_attachment_id:
            update_vals['first_proposal_attachment_id'] = attachment.id
            
        self.lead_id.write(update_vals)
        
        return attachment

    def action_print_proposal(self):
        """ Opens the report in a new browser tab (print view). """
        self._check_preconditions()
        return self.env.ref('custom_contact_type.action_report_crm_proposal').report_action(self)

    def action_download_proposal(self):
        """ Forces the browser to download the report as a PDF file. """
        self._check_preconditions()
        report_action = self.env.ref('custom_contact_type.action_report_crm_proposal')
        pdf_content, _ = self.env['ir.actions.report']._render_qweb_pdf(report_action.report_name, self.ids)
        file_name = f"Proposal_{self.lead_id.name or 'report'}.pdf"
        
        name_part = self.customer_name or "Customer"
        name_part = name_part.replace(" ", "")
        
        quotation_part = self.quotation_number or "Draft"
        quotation_part_safe = quotation_part.replace("/", "-").replace("\\", "-")
        file_name = f"{name_part}_{quotation_part_safe}.pdf"        

        attachment = self._create_proposal_attachment(pdf_content, file_name)
        
        invoice_data = {
            'lead_id': self.lead_id.id,
            'customer_name': self.customer_name,
            'mobile': self.customer_phone,
            'country_id': self.country_id.id,
            'street': self.street,
            'city': self.city,
            'state_id': self.state_id.id,
            'zip': self.zip,
            'quotation_date': self.invoice_date,
            'car_brand_name': self.car_brand_name,
            'car_model_name': self.car_model_name,
            'car_chassis': self.car_chassis,
            'total_price': sum(line.price * line.quantity for line in self.selected_line_ids),
            'currency_id': self.lead_id.company_currency.id,
            'attachment_id': attachment.id,
            'quotation_number': self.quotation_number,
            'show_reference_column': self.show_reference_column,
            'show_car_brand_column': self.show_car_brand_column,
            'show_car_model_column': self.show_car_model_column,
            'show_chassis_column': self.show_chassis_column,
        }
        
        self.env['invoice.management'].create(invoice_data)
        
        if self.is_first_proposal:
            message = _("First proposal generated and downloaded by %s") % self.env.user.name
            self.lead_id.message_post(body=message, attachment_ids=[attachment.id])
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }
    
    def action_redownload_last_proposal(self):
        """Redownload the last generated proposal"""
        self.ensure_one()
        if not self.lead_id.last_proposal_attachment_id:
            raise UserError(_("No previous proposal found to download."))
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.lead_id.last_proposal_attachment_id.id}?download=true',
            'target': 'self',
        }
    
    @api.depends('street', 'city', 'state_id', 'zip', 'country_id')
    def _compute_customer_address(self):
        for wizard in self:
            parts = [
                wizard.country_id.name,
                wizard.zip,   
                wizard.state_id.name, 
                wizard.city,                                            
                wizard.street
            ]
            wizard.customer_address = ', '.join(part for part in parts if part)

    @api.onchange('country_id')
    def _onchange_country_id(self):
        if self.country_id and self.state_id.country_id != self.country_id:
            self.state_id = False

    @api.depends('lead_id', 'invoice_date')
    def _compute_quotation_number(self):
        """Generate quotation number in format: YYYY/MM/OpportunityName"""
        for wizard in self:
            if wizard.lead_id and wizard.invoice_date:
                year = wizard.invoice_date.strftime('%Y')
                month = wizard.invoice_date.strftime('%m')
                opp_name = wizard.lead_id.name or '00001'
                wizard.quotation_number = f"{year}/{month}/{opp_name}"
            else:
                wizard.quotation_number = ''

    @api.depends('selected_line_ids')
    def _compute_show_car_details(self):
        """Check if all selected lines are from the same car"""
        for wizard in self:
            if wizard.selected_line_ids:
                car_ids = wizard.selected_line_ids.mapped('car_id')
                wizard.show_car_details = len(car_ids) == 1 and car_ids
            else:
                wizard.show_car_details = False

    @api.depends('selected_line_ids', 'show_car_details')
    def _compute_car_info(self):
        """Get car information if all lines are from the same car"""
        for wizard in self:
            if wizard.show_car_details and wizard.selected_line_ids:
                car = wizard.selected_line_ids[0].car_id
                wizard.car_brand_name = car.brand_id.name if car.brand_id else ''
                wizard.car_model_name = car.model_id.name if car.model_id else ''
                wizard.car_chassis = car.vin if car.vin else ''
            else:
                wizard.car_brand_name = ''
                wizard.car_model_name = ''
                wizard.car_chassis = ''
    
    @api.depends('lead_id', 'lead_id.partner_id.partner_custom_type', 'partner_custom_type')
    def _compute_is_company_type(self):
        """Check if partner type is a company type"""
        company_types = ['garage', 'whole_sales', 'company', 'wholesales']
        for wizard in self:
            partner_type = wizard.partner_custom_type
            
            if not partner_type and wizard.lead_id and wizard.lead_id.partner_id:
                partner_type = wizard.lead_id.partner_id.partner_custom_type
            
            wizard.is_company_type = partner_type in company_types
    
    @api.depends('lead_id', 'lead_id.partner_id.partner_custom_type', 'partner_custom_type')
    def _compute_is_person_type(self):
        """Check if partner type is a person type"""
        person_types = ['person', 'freelancer']
        for wizard in self:
            partner_type = wizard.partner_custom_type
            
            if not partner_type and wizard.lead_id and wizard.lead_id.partner_id:
                partner_type = wizard.lead_id.partner_id.partner_custom_type
            
            wizard.is_person_type = partner_type in person_types
    
    @api.depends('is_company_type', 'is_person_type')
    def _compute_customer_name_label(self):
        """Compute the label for customer name field"""
        for wizard in self:
            if wizard.is_company_type:
                wizard.customer_name_label = 'Company Name'
            else:
                wizard.customer_name_label = 'Customer Name'
    
    @api.onchange('lead_id')
    def _onchange_lead_id(self):
        """Recalculate computed fields when lead changes"""
        if self.lead_id:
            self._compute_is_company_type()
            self._compute_is_person_type()