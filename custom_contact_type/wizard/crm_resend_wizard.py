from odoo import models, fields, api, _
from odoo.exceptions import UserError

class CrmResendWizard(models.TransientModel):
    _name = 'crm.resend.wizard'
    _description = 'Resend Proposal Options Wizard'

    lead_id = fields.Many2one('crm.lead', string='Opportunity', required=True, readonly=True)

    @api.model
    def default_get(self, fields):
        res = super(CrmResendWizard, self).default_get(fields)
        if self.env.context.get('active_model') == 'crm.lead' and self.env.context.get('active_id'):
            res['lead_id'] = self.env.context.get('active_id')
        return res

    def action_new_proposal(self):
        self.ensure_one()
        default_lines = [(6, 0, self.lead_id.customer_need_line_ids.ids)]
        
        wizard = self.env['crm.proposal.wizard'].create({
            'lead_id': self.lead_id.id,
            'customer_name': self.lead_id.partner_id.name if self.lead_id.partner_id else (self.lead_id.partner_name or self.lead_id.name),
            'customer_phone': self.lead_id.mobile or self.lead_id.phone or '',
            'invoice_date': fields.Datetime.now(),
            'selected_line_ids': default_lines,
            'city': self.lead_id.city,
            'state_id': self.lead_id.state_id.id,
            'zip': self.lead_id.zip,
            'country_id': self.lead_id.country_id.id,
        })
        stage_name = 'Waiting for Response'
        next_stage = self.env['crm.stage'].search([('name', '=', stage_name)], limit=1)
        if next_stage and self.lead_id.stage_id != next_stage:
            self.lead_id.write({
                'stage_id': next_stage.id,
                'proposal_sent': True
            })
        
        return {
            'name': _('Generate New Customer Proposal'),
            'type': 'ir.actions.act_window',
            'res_model': 'crm.proposal.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'context': {
                'is_first_proposal': False 
            }
        }

    def action_redownload_last(self):
        self.ensure_one()
        if not self.lead_id.last_proposal_attachment_id:
            raise UserError(_("No previous proposal found to download."))
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.lead_id.last_proposal_attachment_id.id}?download=true',
            'target': 'self',
        }