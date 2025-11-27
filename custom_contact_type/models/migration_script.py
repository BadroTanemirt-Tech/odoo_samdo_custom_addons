from odoo import api, fields, models
import logging

_logger = logging.getLogger(__name__)

class CRMLeadMigration(models.Model):
    _inherit = 'crm.lead'

    def update_stage_entry_dates(self):
        opportunities = self.env['crm.lead'].search([
            ('type', '=', 'opportunity'),
            ('stage_entry_date', '=', False),
            ('create_date', '!=', False)
        ])
        
        for opp in opportunities:
            opp.write({
                'stage_entry_date': opp.create_date,
                'last_stage_id': opp.stage_id.id
            })
        
        _logger.info(f"Updated stage_entry_date for {len(opportunities)} opportunities")
        return True

    def check_and_mark_overdue_opportunities(self):
        from datetime import timedelta
        now = fields.Datetime.now()
        excluded_stage_names = ['Won', 'Lost', 'WON', 'LOST']
        excluded_stages = self.env['crm.stage'].search([('name', 'in', excluded_stage_names)])
        opportunities = self.env['crm.lead'].search([
            ('type', '=', 'opportunity'),
            ('stage_id', 'not in', excluded_stages.ids),
            ('stage_entry_date', '!=', False),
            ('is_overdue', '=', False)
        ])
        overdue_count = 0
        for opp in opportunities:
            stage_name = opp.stage_id.name if opp.stage_id else ''
            time_in_stage = now - opp.stage_entry_date
            is_opp_overdue = False            
            if stage_name == 'New Lead' and time_in_stage >= timedelta(days=1):
                is_opp_overdue = True
            elif stage_name == 'Needs Identification' and time_in_stage >= timedelta(days=2):
                is_opp_overdue = True
            elif stage_name == 'Vendor Sourcing' and time_in_stage >= timedelta(days=1):
                is_opp_overdue = True
            elif stage_name == 'Proposal Sent' and time_in_stage >= timedelta(days=1):
                is_opp_overdue = True
            elif stage_name == 'Waiting for Response':
                if not opp.call_1_done:
                    time_since_entry = now - opp.stage_entry_date
                    if time_since_entry >= timedelta(days=1):
                        is_opp_overdue = True
                elif opp.call_1_done and not opp.call_2_done:
                    if opp.call_1_pressed_date:
                        time_since_call_1 = now - opp.call_1_pressed_date
                        if time_since_call_1 >= timedelta(days=1):
                            is_opp_overdue = True
                elif opp.call_1_done and opp.call_2_done and not opp.call_3_done:
                    if opp.call_2_pressed_date:
                        time_since_call_2 = now - opp.call_2_pressed_date
                        if time_since_call_2 >= timedelta(days=2):
                            is_opp_overdue = True
                elif opp.call_1_done and opp.call_2_done and opp.call_3_done:
                    if opp.call_3_pressed_date:
                        time_since_call_3 = now - opp.call_3_pressed_date
                        if time_since_call_3 >= timedelta(days=3):
                            is_opp_overdue = True
            if is_opp_overdue:
                opp.write({'is_overdue': True})
                overdue_count += 1
        _logger.info(f"Marked {overdue_count} opportunities as overdue")
        return True