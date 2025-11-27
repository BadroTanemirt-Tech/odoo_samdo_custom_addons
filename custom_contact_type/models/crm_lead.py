from datetime import timedelta
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from odoo.osv import expression
import re
import logging

_logger = logging.getLogger(__name__)

class CRMLead(models.Model):
    _inherit = 'crm.lead'

    global_search = fields.Char(string="Global Search",search='_search_global',store=False)
    date_from = fields.Date(string="Date From",search='_search_date_from',store=False)
    date_to = fields.Date(string="Date To",search='_search_date_to',store=False)
    expected_revenue = fields.Monetary(string='Expected Revenue', compute='_compute_revenue_and_cost_from_lines',readonly=True, store=True,currency_field='company_currency', tracking=True)
    expected_cost = fields.Monetary(string='Expected Cost',compute='_compute_revenue_and_cost_from_lines',readonly=True,store=True,currency_field='company_currency')
    last_need_sequence = fields.Integer(string="Last Need Sequence", default=0, copy=False)
    customer_need_line_ids = fields.One2many('customer.need.line', 'lead_id', string='Customer Needs')
    first_vendor_id = fields.Many2one(
        'vendor.list.names',
        string='First Vendor',
        compute='_compute_first_vendor_details',
        store=True
    )
    vendor_type = fields.Selection(
        related='first_vendor_id.vendor_type',
        string='Vendor Type',
        store=True,
        readonly=True
    )
    show_download_customer_needs_button = fields.Boolean(
        string='Show Download Customer Needs',
        compute='_compute_show_download_button'
    )
    car_display_name = fields.Char(string="Car Name", compute='_compute_car_details', store=False, readonly=True)
    car_brand_id = fields.Many2one('car.brand', string="Car Brand", compute='_compute_car_details', store=False, readonly=True)
    car_model_id = fields.Many2one('car.model', string="Car Model", compute='_compute_car_details', store=False, readonly=True)
    car_engine_id = fields.Many2one('car.engine', string="Engine", compute='_compute_car_details', store=False, readonly=True)
    car_fuel_type = fields.Selection([('petrol', 'Petrol'), ('diesel', 'Diesel'), ('electric', 'Electric'), ('hybrid', 'Hybrid')],string="Fuel Type", compute='_compute_car_details', store=False)
###################
    car_vin_display = fields.Char(string="VIN/CHASSIS", compute='_compute_car_vin_display', store=True, readonly=True)
###################
    car_year_display = fields.Char(string="Year", compute='_compute_car_details', store=False, readonly=True)
    #car_license_plate_display = fields.Char(string="License Plate", compute='_compute_car_details', store=False, readonly=True)
    #car_notes_display = fields.Text(string="Car Notes", compute='_compute_car_details', store=False, readonly=True)
    customer_car_notes = fields.Text(string="Car Notes",related='selected_customer_car_id.notes',readonly=False)
    car_image_display = fields.Image(string="Car Photo", compute='_compute_car_details', store=False, readonly=True)
    vin_image_display = fields.Image(string="VIN Photo", compute='_compute_car_details', store=False, readonly=True)
    selected_customer_car_id = fields.Many2one('customer.car', string='Customer Car', domain="[('partner_id', '=?', partner_id)]")
    car_id = fields.Many2one('customer.car', string='Customer Car Old', compute='_compute_car_id', store=True)
    phone_selection = fields.Char(string='Phone Search',help="Search and select from existing contacts by phone number")
    first_need_car_display = fields.Char(string="First Car",compute='_compute_first_need_car_details')
    first_need_car_brand_logo = fields.Binary(string="First Car Brand Logo",compute='_compute_first_need_car_details')
    first_car_brand_id = fields.Many2one('car.brand', string='First Car Brand',compute='_compute_first_need_details',store=True,readonly=True)
    first_car_model_id = fields.Many2one('car.model', string='First Car Model',compute='_compute_first_need_details',store=True,readonly=True)
    first_nature_of_the_part = fields.Selection(related='customer_need_line_ids.nature_of_the_part',string='First Nature of the Part',store=True,readonly=True)
    stage_entry_date = fields.Datetime(string='Stage Entry Date', readonly=True, help="Date when the opportunity entered the current stage")
    last_stage_id = fields.Many2one('crm.stage', string='Last Stage', readonly=True)
    can_set_invoice = fields.Boolean(string="Can Set Invoice", compute='_compute_can_set_invoice')
    proposal_sent = fields.Boolean(string="Proposal Sent", default=False, copy=False, readonly=True)
    call_1_pressed_date = fields.Datetime(string='Call 1 Pressed Date', readonly=True, copy=False)
    call_2_pressed_date = fields.Datetime(string='Call 2 Pressed Date', readonly=True, copy=False)
    call_3_pressed_date = fields.Datetime(string='Call 3 Pressed Date', readonly=True, copy=False)
    show_stage_buttons = fields.Boolean(string='Show Stage Buttons', compute='_compute_show_stage_buttons', store=False)
    show_proposal_button = fields.Boolean(string='Show Proposal Button', compute='_compute_show_buttons', store=False)
    show_resend_button = fields.Boolean(string='Show Resend Button', compute='_compute_show_buttons', store=False)
    show_call_1_button = fields.Boolean(string="Show Call 1", compute='_compute_show_buttons', store=False)
    show_recall_1_button = fields.Boolean(string="Show Recall 1", compute='_compute_show_buttons', store=False)
    show_call_2_button = fields.Boolean(string="Show Call 2", compute='_compute_show_buttons', store=False)
    show_recall_2_button = fields.Boolean(string="Show Recall 2", compute='_compute_show_buttons', store=False)
    show_call_3_button = fields.Boolean(string="Show Call 3", compute='_compute_show_buttons', store=False)
    show_recall_3_button = fields.Boolean(string="Show Recall 3", compute='_compute_show_buttons', store=False)    
    call_1_done = fields.Boolean(string="Call 1 Done", default=False, copy=False)
    call_2_done = fields.Boolean(string="Call 2 Done", default=False, copy=False)
    call_3_done = fields.Boolean(string="Call 3 Done", default=False, copy=False)
    is_overdue = fields.Boolean(string="Is Overdue", compute='_compute_is_overdue', store=True, copy=False)
    card_color_state = fields.Selection([
        ('yellow', 'Yellow'),
        ('orange', 'Orange'),
        ('red', 'Red'),
        ('normal', 'Normal')
    ], string="Card Color State", compute='_compute_card_color_state', store=True, readonly=False)
    card_color_code = fields.Char(
        string="Card Color Code",
        compute='_compute_card_color_code',
        store=False,
        help="Hex color code for the card background"
    )
    custom_colors_json = fields.Char(
        string="Custom Colors JSON",
        compute='_compute_custom_colors_json',
        store=False,
        help="JSON string containing custom colors (yellow, orange, red) for dynamic color selection"
    )
    stage_timer_deadline = fields.Datetime(
        string="Stage Timer Deadline",
        compute='_compute_stage_timer_info',
        store=False,
        help="Represents when the current stage timer expires based on automation rules."
    )
    stage_timer_seconds_total = fields.Integer(
        string="Stage Timer Total Seconds",
        compute='_compute_stage_timer_info',
        store=False,
        help="Total amount of seconds allocated to the current stage timer."
    )
    stage_timer_seconds_left = fields.Integer(
        string="Stage Timer Seconds Left",
        compute='_compute_stage_timer_info',
        store=False,
        help="Remaining seconds before the current stage timer elapses."
    )
    stage_timer_state = fields.Selection(
        [
            ('disabled', 'Not Tracked'),
            ('ok', 'On Track'),
            ('warning', 'Warning'),
            ('danger', 'Critical'),
            ('expired', 'Expired'),
        ],
        string="Stage Timer State",
        compute='_compute_stage_timer_info',
        store=False,
        help="Visual state for the kanban timer based on the remaining time."
    )
    stage_timer_display = fields.Char(
        string="Stage Timer Display",
        compute='_compute_stage_timer_info',
        store=False,
        help="Readable countdown text rendered on the kanban card."
    )
    formatted_create_date = fields.Char(string="Creation Date", compute='_compute_formatted_create_date',store=True)
    vendor_reminder_1_pressed_date = fields.Datetime(string='Reminder 1 Pressed Date', readonly=True, copy=False)
    vendor_reminder_2_pressed_date = fields.Datetime(string='Reminder 2 Pressed Date', readonly=True, copy=False)
    vendor_reminder_1_activity_done = fields.Boolean(string='Reminder 1 Activity Done', default=False, copy=False)
    show_vendor_reminder_1 = fields.Boolean(string="Show Reminder 1", compute='_compute_vendor_reminder_buttons')
    show_vendor_reminder_1_locked = fields.Boolean(string="Show Reminder 1 Locked", compute='_compute_vendor_reminder_buttons')
    show_vendor_reminder_2 = fields.Boolean(string="Show Reminder 2", compute='_compute_vendor_reminder_buttons')
    show_vendor_reminder_2_locked = fields.Boolean(string="Show Reminder 2 Locked", compute='_compute_vendor_reminder_buttons')
    partner_custom_type = fields.Selection(
            related='partner_id.partner_custom_type',
            string='Contact Type',
            store=True,
            readonly=True
        )
    first_proposal_attachment_id = fields.Many2one('ir.attachment', string='First Proposal Attachment', copy=False)
    last_proposal_attachment_id = fields.Many2one('ir.attachment', string='Last Proposal Attachment', copy=False)
    proposal_generated_count = fields.Integer(string='Proposal Generated Count', default=0, copy=False)
    mobile_country_id = fields.Many2one(
        'res.country', 
        string='Mobile Country',
        store=True
    )

    @api.onchange('mobile')
    def _onchange_mobile_detect_country(self):
        """Auto-detect country when mobile changes"""
        if self.mobile and not self.mobile_country_id:
            phone_digits = ''.join(c for c in str(self.mobile) if c.isdigit())
            if phone_digits.startswith('00'):
                phone_digits = phone_digits[2:]
            
            if phone_digits:
                for length in [4, 3, 2, 1]:
                    if len(phone_digits) >= length:
                        code = phone_digits[:length]
                        try:
                            country = self.env['res.country'].search([
                                ('phone_code', '=', int(code))
                            ], limit=1)
                            if country:
                                self.mobile_country_id = country.id
                                break
                        except:
                            pass

    def action_update_mobile_country(self):
        """
        Manually trigger the mobile country detection for selected records.
        This is intended to be called from a server action to fix old data.
        """
        _logger.info(f"Starting manual mobile country update for {len(self)} leads...")
        updated_count = 0
        for lead in self:
            try:
                old_country_id = lead.mobile_country_id.id
                
                lead._onchange_mobile_detect_country()
                
                if lead.mobile_country_id.id != old_country_id:
                    updated_count += 1
                    _logger.info(f"Updated country for lead {lead.name} (ID: {lead.id}) to {lead.mobile_country_id.name}")

            except Exception as e:
                _logger.error(f"Failed to update mobile country for lead {lead.id}: {str(e)}")
        
        _logger.info(f"Finished manual mobile country update. {updated_count} records were updated.")
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Mobile Country Update Completed',
                'message': f'Checked {len(self)} records and updated the country for {updated_count} records.',
                'type': 'success',
                'sticky': False,
            }
        }

    def _get_stage_time_tracking_info(self):
        """
        Returns a tuple (reference_date, time_limit) that represents when the timer
        started and how long it lasts for the current stage, using configurable settings.
        Falls back to hardcoded values if no configuration exists.
        """
        stage_name = self.stage_id.name if self.stage_id else ''
        excluded_stage_names = ['Won', 'Lost', 'WON', 'LOST']
        if stage_name in excluded_stage_names:
            return False, False

        # Try to get configuration for this stage
        stage_config = self.env['crm.stage.config'].get_config_for_stage(self.stage_id.id)
        
        # Initialize stage_entry_date for old stages that don't have it
        reference_date = self.stage_entry_date
        if not reference_date:
            # For old stages without stage_entry_date, use create_date as fallback
            reference_date = self.create_date or fields.Datetime.now()
            # Auto-initialize stage_entry_date for old stages (only if stage_config exists and timer is enabled)
            if stage_config and stage_config.enable_timer:
                # Only auto-initialize if we're in a stage that has timer enabled
                # This prevents unnecessary writes for stages that don't need timers
                self.stage_entry_date = reference_date
                _logger.info(f"🔄 Auto-initialized stage_entry_date for old lead {self.name} (Stage: {stage_name})")
        
        time_limit = None

        if stage_config and stage_config.enable_timer:
            # Use configurable settings
            time_limit = stage_config.get_time_limit(self)
            #_logger.info(f"📊 Stage config found for {stage_name}: time_limit={time_limit}, total_seconds={time_limit.total_seconds() if time_limit else 'N/A'}")
            if stage_config.is_waiting_response and self.stage_id.name == 'Waiting for Response':
                # Adjust reference date for Waiting for Response stage
                if not self.call_1_done:
                    reference_date = self.stage_entry_date
                elif self.call_1_done and not self.call_2_done:
                    reference_date = self.call_1_pressed_date or reference_date
                elif self.call_1_done and self.call_2_done and not self.call_3_done:
                    reference_date = self.call_2_pressed_date or reference_date
                elif self.call_1_done and self.call_2_done and self.call_3_done:
                    reference_date = self.call_3_pressed_date or reference_date
        else:
            #_logger.warning(f"⚠️ No stage config found for {stage_name} (ID: {self.stage_id.id if self.stage_id else 'None'}), using fallback")
            # Fallback to hardcoded values
            if stage_name == 'New Lead':
                time_limit = timedelta(days=1)
            elif stage_name == 'Needs Identification':
                time_limit = timedelta(days=2)
            elif stage_name == 'Vendor Sourcing':
                time_limit = timedelta(days=1)
            elif stage_name == 'Proposal Sent':
                time_limit = timedelta(days=1)
            elif stage_name == 'Waiting for Response':
                if not self.call_1_done:
                    time_limit = timedelta(days=1)
                elif self.call_1_done and not self.call_2_done:
                    reference_date = self.call_1_pressed_date or reference_date
                    time_limit = timedelta(days=1)
                elif self.call_1_done and self.call_2_done and not self.call_3_done:
                    reference_date = self.call_2_pressed_date or reference_date
                    time_limit = timedelta(days=2)
                elif self.call_1_done and self.call_2_done and self.call_3_done:
                    reference_date = self.call_3_pressed_date or reference_date
                    time_limit = timedelta(days=3)

        if not reference_date or not time_limit:
            return False, False

        return reference_date, time_limit

    @api.depends('stage_id', 'stage_entry_date', 'call_1_done', 'call_2_done', 'call_3_done',
                 'call_1_pressed_date', 'call_2_pressed_date', 'call_3_pressed_date')
    def _compute_is_overdue(self):
        """
        Compute is_overdue flag based on time in stage.
        True when time percentage >= 100% (red_threshold).
        Optimized to batch load stage configs.
        """
        if not self:
            return
        
        now = fields.Datetime.now()
        excluded_stage_names = ['Won', 'Lost', 'WON', 'LOST']
        
        # Batch load all stage configs in a single query
        stage_ids = self.mapped('stage_id').ids
        stage_configs = {}
        if stage_ids:
            configs = self.env['crm.stage.config'].search([
                ('stage_id', 'in', stage_ids),
                ('active', '=', True)
            ])
            stage_configs = {config.stage_id.id: config for config in configs}
        
        for lead in self:
            try:
                # Exclude Won/Lost stages
                stage_name = lead.stage_id.name if lead.stage_id else ''
                if stage_name in excluded_stage_names:
                    lead.is_overdue = False
                    continue
                
                reference_date, time_limit = lead._get_stage_time_tracking_info()
                if not reference_date or not time_limit:
                    lead.is_overdue = False
                    continue

                time_in_stage = now - reference_date
                total_seconds_limit = time_limit.total_seconds()
                total_seconds_elapsed = time_in_stage.total_seconds()

                if total_seconds_limit > 0:
                    time_percentage = (total_seconds_elapsed / total_seconds_limit) * 100
                    
                    # Get stage configuration from pre-loaded dict
                    stage_config = stage_configs.get(lead.stage_id.id) if lead.stage_id else None
                    
                    if stage_config and stage_config.enable_timer:
                        # Overdue when percentage >= red_threshold (default 100%)
                        lead.is_overdue = time_percentage >= stage_config.red_threshold
                    else:
                        # Default: overdue when >= 100%
                        lead.is_overdue = time_percentage >= 100.0
                else:
                    lead.is_overdue = False

            except Exception as e:
                _logger.error(f"Error computing is_overdue for lead {lead.id}: {str(e)}")
                lead.is_overdue = False
    
    @api.depends('stage_id', 'stage_entry_date', 'call_1_done', 'call_2_done', 'call_3_done',
                 'call_1_pressed_date', 'call_2_pressed_date', 'call_3_pressed_date', 'is_overdue')
    def _compute_card_color_state(self):
        """
        Compute card color state based on time in stage using configurable thresholds.
        Falls back to default thresholds (50%, 75%, 100%) if no configuration exists.
        This is a stored computed field.
        Optimized to batch load stage configs.
        """
        if not self:
            return
        
        now = fields.Datetime.now()
        excluded_stage_names = ['Won', 'Lost', 'WON', 'LOST']
        
        # Batch load all stage configs in a single query
        stage_ids = self.mapped('stage_id').ids
        stage_configs = {}
        if stage_ids:
            configs = self.env['crm.stage.config'].search([
                ('stage_id', 'in', stage_ids),
                ('active', '=', True)
            ])
            stage_configs = {config.stage_id.id: config for config in configs}
        
        for lead in self:
            try:
                # Exclude Won/Lost stages
                stage_name = lead.stage_id.name if lead.stage_id else ''
                if stage_name in excluded_stage_names:
                    lead.card_color_state = False
                    continue
                
                reference_date, time_limit = lead._get_stage_time_tracking_info()
                if not reference_date or not time_limit:
                    lead.card_color_state = False
                    continue

                time_in_stage = now - reference_date
                total_seconds_limit = time_limit.total_seconds()
                total_seconds_elapsed = time_in_stage.total_seconds()

                if total_seconds_limit > 0:
                    time_percentage = (total_seconds_elapsed / total_seconds_limit) * 100

                    # Get stage configuration from pre-loaded dict
                    stage_config = stage_configs.get(lead.stage_id.id) if lead.stage_id else None
                    
                    if stage_config and stage_config.enable_timer:
                        # Use configurable thresholds
                        color_state = stage_config.get_color_state(time_percentage)
                        lead.card_color_state = color_state
                    else:
                        # Fallback to default thresholds
                        if time_percentage < 50:
                            lead.card_color_state = 'yellow'
                        elif time_percentage < 75:
                            lead.card_color_state = 'orange'
                        else:
                            lead.card_color_state = 'red'
                else:
                    lead.card_color_state = False

            except Exception as e:
                _logger.error(f"Error computing card color state for lead {lead.id}: {str(e)}")
                lead.card_color_state = False
    
    @api.depends('card_color_state', 'stage_id')
    def _compute_card_color_code(self):
        """
        Compute card color code based on card_color_state and stage configuration.
        This is a non-stored computed field that depends on card_color_state.
        Optimized to batch load stage configs.
        """
        if not self:
            return
        
        excluded_stage_names = ['Won', 'Lost', 'WON', 'LOST']
        default_colors = {
            'yellow': '#FFC107',
            'orange': '#FF9800',
            'red': '#F44336'
        }
        
        # Batch load all stage configs in a single query
        stage_ids = self.mapped('stage_id').ids
        stage_configs = {}
        if stage_ids:
            configs = self.env['crm.stage.config'].search([
                ('stage_id', 'in', stage_ids),
                ('active', '=', True)
            ])
            stage_configs = {config.stage_id.id: config for config in configs}
        
        for lead in self:
            try:
                # Exclude Won/Lost stages
                stage_name = lead.stage_id.name if lead.stage_id else ''
                if stage_name in excluded_stage_names:
                    lead.card_color_code = False
                    continue
                
                if not lead.card_color_state or lead.card_color_state == 'normal':
                    lead.card_color_code = False
                    continue
                
                # Get stage configuration from pre-loaded dict
                stage_config = stage_configs.get(lead.stage_id.id) if lead.stage_id else None
                
                if stage_config and stage_config.enable_timer:
                    # Get custom color code if available
                    color_code = stage_config.get_color_code(lead.card_color_state)
                    lead.card_color_code = color_code
                else:
                    # Fallback to default colors
                    lead.card_color_code = default_colors.get(lead.card_color_state, False)
                    
            except Exception as e:
                _logger.error(f"Error computing card color code for lead {lead.id}: {str(e)}")
                lead.card_color_code = False

    @api.depends('stage_id', 'card_color_state')
    def _compute_custom_colors_json(self):
        """
        Compute custom colors JSON string containing yellow, orange, and red colors
        from stage configuration for dynamic color selection in frontend.
        Optimized to batch load stage configs.
        """
        import json
        if not self:
            return
        
        excluded_stage_names = ['Won', 'Lost', 'WON', 'LOST']
        default_json = json.dumps({
            'yellow': '#FFC107',
            'orange': '#FF9800',
            'red': '#F44336',
            'yellow_threshold': 50.0,
            'orange_threshold': 75.0,
            'red_threshold': 100.0
        })
        
        # Batch load all stage configs in a single query
        stage_ids = self.mapped('stage_id').ids
        stage_configs = {}
        if stage_ids:
            configs = self.env['crm.stage.config'].search([
                ('stage_id', 'in', stage_ids),
                ('active', '=', True)
            ])
            stage_configs = {config.stage_id.id: config for config in configs}
        
        for lead in self:
            try:
                # Exclude Won/Lost stages
                stage_name = lead.stage_id.name if lead.stage_id else ''
                if stage_name in excluded_stage_names:
                    lead.custom_colors_json = default_json
                    continue
                
                # Get stage configuration from pre-loaded dict
                stage_config = stage_configs.get(lead.stage_id.id) if lead.stage_id else None
                
                if stage_config and stage_config.enable_timer:
                    # Get custom colors or use defaults
                    yellow_color = stage_config.yellow_color if stage_config.yellow_color and stage_config.yellow_color.strip() else '#FFC107'
                    orange_color = stage_config.orange_color if stage_config.orange_color and stage_config.orange_color.strip() else '#FF9800'
                    red_color = stage_config.red_color if stage_config.red_color and stage_config.red_color.strip() else '#F44336'
                    # Get thresholds
                    yellow_threshold = stage_config.yellow_threshold
                    orange_threshold = stage_config.orange_threshold
                    red_threshold = stage_config.red_threshold
                else:
                    # Default colors
                    yellow_color = '#FFC107'
                    orange_color = '#FF9800'
                    red_color = '#F44336'
                    # Default thresholds
                    yellow_threshold = 50.0
                    orange_threshold = 75.0
                    red_threshold = 100.0
                
                # Create JSON string with colors and thresholds
                colors_dict = {
                    'yellow': yellow_color,
                    'orange': orange_color,
                    'red': red_color,
                    'yellow_threshold': yellow_threshold,
                    'orange_threshold': orange_threshold,
                    'red_threshold': red_threshold
                }
                lead.custom_colors_json = json.dumps(colors_dict)
                
            except Exception as e:
                _logger.error(f"Error computing custom colors JSON for lead {lead.id}: {str(e)}")
                lead.custom_colors_json = default_json

    def _format_stage_timer_display(self, seconds_left):
        seconds_left = max(int(seconds_left), 0)
        if seconds_left <= 0:
            return _('Expired')
        days, remainder = divmod(seconds_left, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, seconds = divmod(remainder, 60)
        if days:
            return _('%s d %02d:%02d:%02d') % (days, hours, minutes, seconds)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    @api.depends('stage_id', 'stage_entry_date', 'call_1_done', 'call_2_done', 'call_3_done',
                 'call_1_pressed_date', 'call_2_pressed_date', 'call_3_pressed_date')
    def _compute_stage_timer_info(self):
        """
        Compute the data necessary to render the live stage timer on the kanban card.
        """
        now = fields.Datetime.now()
        excluded_stage_names = ['Won', 'Lost', 'WON', 'LOST']
        for lead in self:
            # Exclude Won/Lost stages
            stage_name = lead.stage_id.name if lead.stage_id else ''
            if stage_name in excluded_stage_names:
                lead.stage_timer_deadline = False
                lead.stage_timer_seconds_total = 0
                lead.stage_timer_seconds_left = 0
                lead.stage_timer_state = 'disabled'
                lead.stage_timer_display = False
                continue
            
            reference_date, time_limit = lead._get_stage_time_tracking_info()
            if not reference_date or not time_limit:
                lead.stage_timer_deadline = False
                lead.stage_timer_seconds_total = 0
                lead.stage_timer_seconds_left = 0
                lead.stage_timer_state = 'disabled'
                lead.stage_timer_display = False
                continue

            deadline = reference_date + time_limit
            total_seconds = int(time_limit.total_seconds())
            seconds_left = int((deadline - now).total_seconds())

            lead.stage_timer_deadline = deadline
            lead.stage_timer_seconds_total = max(total_seconds, 0)
            lead.stage_timer_seconds_left = seconds_left

            if lead.is_overdue:
                lead.stage_timer_state = 'expired'
                lead.stage_timer_display = _('Expired')
                continue

            safe_seconds_left = max(seconds_left, 0)
            ratio_left = safe_seconds_left / total_seconds if total_seconds else 0

            if ratio_left <= 0.25:
                lead.stage_timer_state = 'danger'
            elif ratio_left <= 0.5:
                lead.stage_timer_state = 'warning'
            else:
                lead.stage_timer_state = 'ok'

            lead.stage_timer_display = lead._format_stage_timer_display(safe_seconds_left)

    def update_card_colors_manually(self):
        """"""
        opportunities = self.search([('type', '=', 'opportunity')])
        for opp in opportunities:
            opp._compute_card_color_state()
        _logger.info(f"Manually updated card colors for {len(opportunities)} opportunities")
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Card Colors Updated',
                'message': f'Successfully updated colors for {len(opportunities)} opportunities',
                'type': 'success',
                'sticky': False,
            }
        }                

    @api.model
    def update_all_card_colors_cron(self):
        """Update card colors for ALL opportunities - called from server action"""
        opportunities = self.search([('type', '=', 'opportunity')])
        count = 0
        for opp in opportunities:
            opp._compute_card_color_state()
            count += 1
        _logger.info(f"Server Action: Updated card colors for {count} opportunities")
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Card Colors Updated',
                'message': f'Successfully updated colors for {count} opportunities',
                'type': 'success',
                'sticky': False,
            }
        }

    @api.depends('create_date')
    def _compute_formatted_create_date(self):
        """
        Computes the create_date in 'HH:MM:SS DD/MM/YYYY' format.
        """
        for lead in self:
            if lead.create_date:
                lead.formatted_create_date = lead.create_date.strftime('%H:%M:%S %d/%m/%Y')
            else:
                lead.formatted_create_date = False

    @api.depends('customer_need_line_ids.car_id.brand_id', 'customer_need_line_ids.car_id.model_id')
    def _compute_first_need_details(self):
        for lead in self:
            if lead.customer_need_line_ids:
                first_line = lead.customer_need_line_ids[0]
                lead.first_car_brand_id = first_line.car_id.brand_id
                lead.first_car_model_id = first_line.car_id.model_id
            else:
                lead.first_car_brand_id = False
                lead.first_car_model_id = False

    @api.depends('selected_customer_car_id')
    def _compute_car_id(self):
        for lead in self:
            lead.car_id = lead.selected_customer_car_id

    @api.model
    def get_phone_suggestions(self, search_term):
        if not search_term or len(search_term) < 2:
            return []
        try:
            clean_term = self._clean_phone_number(search_term)
            domain = [
                '|', '|', '|',
                ('phone', 'ilike', search_term),
                ('mobile', 'ilike', search_term),
                ('phone', 'ilike', clean_term),
                ('mobile', 'ilike', clean_term)
            ]
            partners = self.env['res.partner'].search(domain, limit=10)
            results = []
            seen_phones = set()            
            for partner in partners:
                phones = [partner.phone, partner.mobile]
                for phone in phones:
                    if phone and phone not in seen_phones:
                        customer_cars = []
                        if hasattr(partner, 'customer_car_ids'):
                            for car in partner.customer_car_ids:
                                customer_cars.append({
                                    'id': car.id,
                                    'name': car.name_get()[0][1] if car.name_get() else car.name,
                                    'brand': car.brand_id.name if car.brand_id else '',
                                    'model': car.model_id.name if car.model_id else '',
                                    'year': car.year or '',
                                    'vin': car.vin or '',
                                    #'license_plate': car.license_plate or ''
                                })
                        results.append({
                            'label': f"{phone} - {partner.name}",
                            'value': phone,
                            'phone': phone,
                            'name': partner.name,
                            'email': partner.email or '',
                            'partner_id': partner.id,
                            'street': partner.street or '',
                            'street2': partner.street2 or '',
                            'city': partner.city or '',
                            'state_id': partner.state_id.id if partner.state_id else False,
                            'country_id': partner.country_id.id if partner.country_id else False,
                            'zip': partner.zip or '',
                            'website': partner.website or '',
                            'is_company': partner.is_company,
                            'customer_cars': customer_cars,
                            'type': 'customer' if partner.is_company else 'contact'
                        })
                        seen_phones.add(phone)
            if len(results) < 10:
                lead_domain = [
                    '|',
                    ('phone', 'ilike', search_term),
                    ('phone', 'ilike', clean_term),
                    ('id', '!=', self.id if self.id else 0)
                ]
                recent_leads = self.env['crm.lead'].search(
                    lead_domain, 
                    limit=10 - len(results),
                    order='create_date desc'
                )
                for lead in recent_leads:
                    if lead.phone and lead.phone not in seen_phones:
                        display_name = lead.partner_name or lead.name or 'Unknown'
                        results.append({
                             'label': f"{lead.phone} - {display_name}",
                             'value': lead.phone,
                            'phone': lead.phone,
                            'name': display_name,
                            'email': lead.email_from or '',
                            'partner_id': lead.partner_id.id if lead.partner_id else False,
                            'street': lead.street or '',
                            'street2': lead.street2 or '',
                            'city': lead.city or '',
                            'state_id': lead.state_id.id if lead.state_id else False,
                            'country_id': lead.country_id.id if lead.country_id else False,
                            'zip': lead.zip or '',
                            'website': lead.website or '',
                            'is_company': False,
                            'customer_cars': [],
                            'type': 'lead'
                        })
                        seen_phones.add(lead.phone)
            return results
        except Exception as e:
            _logger.error(f"Error in get_phone_suggestions: {str(e)}")
            return []

    def _clean_phone_number(self, phone_number):
        if not phone_number:
            return ''
        cleaned = re.sub(r'[^\d+]', '', phone_number)
        if cleaned.startswith('00'):
            cleaned = '+' + cleaned[2:]
        return cleaned

    def _is_auto_generated_contact_name(self, name):
        if not name:
            return True
        return bool(re.match(r'^Customer\s+\d+$', name, re.IGNORECASE))

    @api.onchange('phone_selection')
    def _onchange_phone_selection(self):
        if self.phone_selection:
            self._fill_contact_info_by_phone(self.phone_selection)
            self.phone_selection = False
    
    def _fill_contact_info_by_phone(self, phone_number):
        if not phone_number:
            return
        partner = self.env['res.partner'].search([
            '|',
            ('phone', '=', phone_number),
            ('mobile', '=', phone_number)
        ], limit=1)
        if partner:
            self.partner_id = partner
            self.phone = partner.phone
            self.mobile = partner.mobile
            if self._is_auto_generated_contact_name(self.partner_name) and partner.name:
                self.partner_name = partner.name
            if not self.email_from and partner.email:
                self.email_from = partner.email
            if not self.street and partner.street:
                self.street = partner.street
            if not self.street2 and partner.street2:
                self.street2 = partner.street2
            if not self.city and partner.city:
                self.city = partner.city
            if not self.state_id and partner.state_id:
                self.state_id = partner.state_id
            if not self.country_id and partner.country_id:
                self.country_id = partner.country_id
            if not self.zip and partner.zip:
                self.zip = partner.zip
            if not self.website and partner.website:
                self.website = partner.website
            if hasattr(partner, 'customer_car_ids') and partner.customer_car_ids and not self.selected_customer_car_id:
                self.selected_customer_car_id = partner.customer_car_ids[0]
        else:
            existing_lead = self.env['crm.lead'].search([
                '|',
                ('phone', '=', phone_number),
                ('mobile', '=', phone_number),
                ('id', '!=', self.id if self.id else 0)
            ], limit=1)
            if existing_lead:
                if self._is_auto_generated_contact_name(self.partner_name) and existing_lead.partner_name:
                    self.partner_name = existing_lead.partner_name
                if not self.email_from and existing_lead.email_from:
                    self.email_from = existing_lead.email_from
                self.phone = phone_number
                self.mobile = phone_number
            else:
                self.mobile = phone_number

    @api.depends('selected_customer_car_id')
    def _compute_car_details(self):
        for lead in self:
            if lead.selected_customer_car_id:
                car = lead.selected_customer_car_id
                lead.car_display_name = car.name_get()[0][1] if car.name_get() else car.name
                lead.car_brand_id = car.brand_id.id if car.brand_id else False
                lead.car_model_id = car.model_id.id if car.model_id else False
                lead.car_engine_id = car.engine_id.id if car.engine_id else False
                lead.car_fuel_type = car.fuel_type
                #lead.car_vin_display = car.vin
                lead.car_year_display = car.year
                #lead.car_license_plate_display = car.license_plate
                #lead.car_notes_display = car.notes
                lead.car_image_display = car.car_photo
                lead.vin_image_display = car.vin_photo
            else:
                lead.car_display_name = False
                lead.car_brand_id = False
                lead.car_model_id = False
                lead.car_engine_id = False
                lead.car_fuel_type = False
                #lead.car_vin_display = False
                lead.car_year_display = False
                #lead.car_license_plate_display = False
                #lead.car_notes_display = False
                lead.car_image_display = False
                lead.vin_image_display = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('phone_selection') and not vals.get('phone'):
                vals['phone'] = vals['phone_selection']
            if vals.get('type') == 'opportunity':
                if not vals.get('phone_selection') and not vals.get('phone') and not vals.get('mobile'):
                    raise UserError(_('You must select a phone number from the search field to create an opportunity.'))
                vals['name'] = self.env['ir.sequence'].next_by_code('crm.lead.opportunity') or _('New')
                if 'stage_entry_date' not in vals:
                    vals['stage_entry_date'] = fields.Datetime.now()
                if 'stage_id' in vals:
                    vals['last_stage_id'] = vals['stage_id']
        return super(CRMLead, self).create(vals_list)

    def write(self, vals):
        old_stage_ids = {}
        new_stage = False
        if vals.get('phone_selection'):
            vals['phone'] = vals['phone_selection']
            
        if 'stage_id' in vals:
            # is_overdue is now a computed field, so we don't need to reset it manually
            # It will be recomputed automatically when stage changes
            new_stage = self.env['crm.stage'].browse(vals['stage_id'])
            
            for lead in self:
                old_stage_ids[lead.id] = lead.stage_id.id
                
                old_stage_name = lead.stage_id.name if lead.stage_id else ''
                new_stage_name = new_stage.name if new_stage else ''
                
                if new_stage_name == 'Proposal Sent' and old_stage_name == 'Vendor Sourcing':
                    vals['proposal_sent'] = False
                    _logger.info(f"Opportunity {lead.name} moved to Proposal Sent stage from Vendor Sourcing - proposal_sent reset to False")
        result = super(CRMLead, self).write(vals)
        if 'stage_id' in vals:
            # Collect all leads that need stage-related updates
            leads_to_update = self.env['crm.lead']
            for lead in self:
                old_stage_id = old_stage_ids.get(lead.id)
                new_stage_id = lead.stage_id.id if lead.stage_id else False
                if old_stage_id != new_stage_id:
                    leads_to_update |= lead
            
            # Update all leads in a single batch operation to avoid serialization conflicts
            if leads_to_update:
                update_vals = {
                    'stage_entry_date': fields.Datetime.now(),
                    'last_stage_id': vals['stage_id'],
                    'call_1_done': False,
                    'call_2_done': False,
                    'call_3_done': False,
                    'call_1_pressed_date': False,
                    'call_2_pressed_date': False,
                    'call_3_pressed_date': False,
                }
                super(CRMLead, leads_to_update).write(update_vals)
                # Force recompute color state and code after stage change
                for lead in leads_to_update:
                    lead._compute_card_color_state()
                    lead._compute_card_color_code()
        if 'customer_need_line_ids' in vals:
            for lead in self:
                lead._check_and_move_stage()                
        return result
    
    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id:
            self.phone = self.partner_id.phone
            self.mobile = self.partner_id.mobile
            if self.partner_id.customer_car_ids:
                self.selected_customer_car_id = self.partner_id.customer_car_ids[0].id
            else:
                self.selected_customer_car_id = False
        else:
            self.selected_customer_car_id = False

    @api.onchange('phone')
    def _onchange_phone_search_partner(self):
        if self.phone and not self.partner_id:
            self._fill_contact_info_by_phone(self.phone)

    @api.onchange('mobile')
    def _onchange_mobile_search_partner(self):
        if self.mobile and not self.partner_id:
            partner = self.env['res.partner'].search([
                ('mobile', '=', self.mobile)
            ], limit=1)
            if partner:
                self.partner_id = partner
                if self._is_auto_generated_contact_name(self.partner_name) and partner.name:
                    self.partner_name = partner.name
                if not self.email_from and partner.email:
                    self.email_from = partner.email
                if hasattr(partner, 'customer_car_ids') and partner.customer_car_ids and not self.selected_customer_car_id:
                    self.selected_customer_car_id = partner.customer_car_ids[0]

    def action_view_customer_cars(self):
        self.ensure_one()
        if not self.partner_id:
            return
        return {
            'type': 'ir.actions.act_window',
            'name': _('Cars of %s') % self.partner_id.name,
            'res_model': 'customer.car',
            'view_mode': 'list,form',
            'domain': [('partner_id', '=', self.partner_id.id)],
            'context': {'default_partner_id': self.partner_id.id},
            'target': 'new',
        }

    @api.depends('selected_customer_car_id.vin')
    def _compute_car_vin_display(self):
        for lead in self:
            if lead.selected_customer_car_id and lead.selected_customer_car_id.vin:
                lead.car_vin_display = lead.selected_customer_car_id.vin
            else:
                lead.car_vin_display = False 
  
    def _resequence_customer_needs(self):
        """Resequences all customer need lines for a given lead."""
        for lead in self:
            current_sequence = 0
            sorted_lines = lead.customer_need_line_ids.sorted(key=lambda r: (r.sequence, r.id))
            for line in sorted_lines:
                current_sequence += 1
                line.sequence = current_sequence
            lead.last_need_sequence = current_sequence   

    @api.depends('customer_need_line_ids.price', 'customer_need_line_ids.cost', 'customer_need_line_ids.quantity')
    def _compute_revenue_and_cost_from_lines(self):
        """
        Calculates the total expected revenue and cost based on the customer need lines with quantity.
        """
        for lead in self:
            total_price = sum(line.price * line.quantity for line in lead.customer_need_line_ids)
            total_cost = sum(line.cost * line.quantity for line in lead.customer_need_line_ids)
            lead.expected_revenue = total_price
            lead.expected_cost = total_cost

    @api.depends('customer_need_line_ids.vendor_company_id')
    def _compute_first_vendor_details(self):
        for lead in self:
            if lead.customer_need_line_ids and lead.customer_need_line_ids[0].vendor_company_id:
                lead.first_vendor_id = lead.customer_need_line_ids[0].vendor_company_id
            else:
                lead.first_vendor_id = False

    @api.depends('stage_id', 'type', 'customer_need_line_ids')
    def _compute_show_download_button(self):
        for lead in self:
            stage_name = lead.stage_id.name if lead.stage_id else ''
            lead.show_download_customer_needs_button = (
                lead.type == 'opportunity'
                and stage_name == 'Vendor Sourcing'
                and bool(lead.customer_need_line_ids)
            )

    @api.depends('customer_need_line_ids.vendor_company_id')
    def _compute_can_set_invoice(self):
        super()._compute_can_set_invoice()
        for lead in self:
            if lead.can_set_invoice:
                continue
            can_set = False
            if lead.customer_need_line_ids:
                for line in lead.customer_need_line_ids:
                    if (line.car_id and
                        line.spare_name_id and
                        line.epc and
                        line.reference and
                        line.quantity > 0 and
                        line.cost > 0 and
                        line.price > 0 and
                        line.nature_of_the_part and
                        line.vendor_company_id):
                        can_set = True
                        break
            lead.can_set_invoice = can_set

    def _search_global(self, operator, value):
        if not value:
            return [('id', 'in', [])]
        search_value = value.strip()
        if not search_value:
            return [('id', 'in', [])]
        try:
            search_domains = [
                ('name', operator, search_value),
                ('partner_id.name', operator, search_value),
                ('partner_name', operator, search_value),
                ('phone', operator, search_value),
                ('mobile', operator, search_value),
                ('email_from', operator, search_value),
                ('car_vin_display', operator, search_value),
                ('selected_customer_car_id.vin', operator, search_value),
                ('selected_customer_car_id.brand_id.name', operator, search_value),
                ('selected_customer_car_id.model_id.name', operator, search_value),
                ('customer_need_line_ids.reference', operator, search_value),
                ('customer_need_line_ids.epc', operator, search_value),
                ('customer_need_line_ids.spare_name_id.name', operator, search_value),
                ('customer_need_line_ids.car_id.name', operator, search_value),
                ('customer_need_line_ids.car_id.vin', operator, search_value),
                ('customer_need_line_ids.nature_of_the_part', operator, search_value),
                ('customer_need_line_ids.vendor_company_id.company_name', operator, search_value),
                ('customer_need_line_ids.vendor_company_id.name', operator, search_value),
                ('customer_need_line_ids.vendor_company_id.vendor_type', operator, search_value),
                ('customer_need_line_ids.vendor_company_id.complete_name', operator, search_value),
                ('street', operator, search_value),
                ('city', operator, search_value),
            ]            
            clean_phone = re.sub(r'[^0-9+]', '', search_value)
            if clean_phone and clean_phone != search_value:
                search_domains.append(('phone', operator, clean_phone))
                search_domains.append(('mobile', operator, clean_phone))
            domain = []
            if len(search_domains) > 1:
                domain.extend(['|'] * (len(search_domains) - 1))
            domain.extend(search_domains)            
            return domain            
        except Exception as e:
            _logger.error("Error in CRM global search: %s", str(e))
            return [('id', 'in', [])]  
                   
    def _search_date_from(self, operator, value):
        if value:
            return [('create_date', '>=', value)]
        return []
    
    def _search_date_to(self, operator, value):
        if value:
            end_date = fields.Date.from_string(value) + timedelta(days=1)
            return [('create_date', '<', end_date)]
        return []  

    def action_fix_duplicates(self):
        _logger.info(f"Starting duplicate fix action for {len(self)} leads.")
        log_messages = []
        try:
            sequence = self.env['ir.sequence'].search([('code', '=', 'crm.lead.opportunity')], limit=1)
            if not sequence:
                raise UserError("Fatal Error: Sequence with code 'crm.lead.opportunity' not found.")
            self.env.cr.execute("SELECT name FROM crm_lead WHERE name ~ '^[0-9]+$'")
            all_numbers = [int(n[0]) for n in self.env.cr.fetchall() if n[0].isdigit()]
            if all_numbers:
                max_number = max(all_numbers)
                next_number = max_number + 1
                sequence.write({'number_next': next_number})
                log_messages.append(f"Log: Sequence counter updated. Next number starts from {next_number}.")
        except Exception as e:
            raise UserError(f"An error occurred during sequence synchronization: {e}")
        leads_to_check = self
        renamed_count = 0
        for lead_name in leads_to_check.mapped('name'):
            duplicated_leads = self.env['crm.lead'].search([('name', '=', lead_name)], order='id asc')
            if len(duplicated_leads) > 1:
                leads_to_rename = duplicated_leads[1:]
                for lead in leads_to_rename:
                    if lead in leads_to_check:
                        old_name = lead.name
                        new_name = self.env['ir.sequence'].next_by_code('crm.lead.opportunity')
                        if new_name:
                            lead.write({'name': new_name})
                            renamed_count += 1
                            log_messages.append(f"FIXED: Opp. (ID: {lead.id}) renamed from {old_name} to {new_name}.")
                            _logger.info(f"Renamed lead ID {lead.id} from {old_name} to {new_name}.")
        if renamed_count > 0:
            title = f"Success! {renamed_count} duplicates fixed."
            message_type = 'success'
        else:
            title = "No duplicates found."
            message_type = 'info'
            
        final_message = "\n".join(log_messages)
        final_message += "\n\nIMPORTANT: Please refresh the page (Ctrl+F5) to see the changes."
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': title,
                'message': final_message,
                'sticky': True,
                'type': message_type,
            }
        }     
    
    @api.depends('customer_need_line_ids', 'customer_need_line_ids.car_id.brand_id', 'customer_need_line_ids.car_id.model_id')
    def _compute_first_need_car_details(self):
        for lead in self:
            lead.first_need_car_display = False
            lead.first_need_car_brand_logo = False
            if lead.customer_need_line_ids:
                first_line = lead.customer_need_line_ids[0]
                if first_line.car_id:
                    lead.first_need_car_display = f"{first_line.car_id.brand_id.name or ''} {first_line.car_id.model_id.name or ''}".strip()
                    image_field_name = 'logo'
                    if hasattr(first_line.car_id.brand_id, image_field_name):
                        lead.first_need_car_brand_logo = getattr(first_line.car_id.brand_id, image_field_name)  
  
    @api.depends('stage_id', 'proposal_sent', 'call_1_done', 'call_2_done', 'call_3_done')
    def _compute_show_buttons(self):
        """
        Compute method for ALL buttons (Proposal, Resend, and Calls).
        """
        for lead in self:
            stage_name = lead.stage_id.name if lead.stage_id else ''
            lead.show_proposal_button = (stage_name == 'Proposal Sent' and not lead.proposal_sent)
            lead.show_resend_button = (stage_name == 'Waiting for Response' and lead.proposal_sent)
            is_waiting_stage = (stage_name == 'Waiting for Response')
            lead.show_stage_buttons = is_waiting_stage
            lead.show_call_1_button = (is_waiting_stage and not lead.call_1_done)
            lead.show_recall_1_button = (is_waiting_stage and lead.call_1_done)
            lead.show_call_2_button = (is_waiting_stage and not lead.call_2_done)
            lead.show_recall_2_button = (is_waiting_stage and lead.call_2_done)
            lead.show_call_3_button = (is_waiting_stage and not lead.call_3_done)
            lead.show_recall_3_button = (is_waiting_stage and lead.call_3_done)                 

    def _get_stage_by_name(self, stage_name):
        return self.env['crm.stage'].search([('name', '=', stage_name)], limit=1)

    def _check_and_move_stage(self):
        self.ensure_one()
        if not self.stage_id:
            return
        max_loops = 10
        for _ in range(max_loops):
            current_stage_id = self.stage_id.id
            current_stage_name = self.stage_id.name
            
            # Check if there's a configuration for auto-transition
            stage_config = self.env['crm.stage.config'].get_config_for_stage(current_stage_id)
            next_stage = False
            
            if stage_config and stage_config.enable_auto_transition:
                # Use configurable auto-transition
                if stage_config.check_transition_condition(self):
                    next_stage = stage_config.target_stage_id
            else:
                # Fallback to hardcoded logic
                if current_stage_name == 'New Lead':
                    if self.customer_need_line_ids:
                        next_stage = self._get_stage_by_name('Needs Identification')
                elif current_stage_name == 'Needs Identification':
                    if self._check_needs_identification_complete():
                        next_stage = self._get_stage_by_name('Vendor Sourcing')            
                elif current_stage_name == 'Vendor Sourcing':
                    if self._check_vendor_sourcing_complete():
                        next_stage = self._get_stage_by_name('Proposal Sent')
                else:
                    break
            
            if next_stage and next_stage.id != current_stage_id:
                self.write({'stage_id': next_stage.id}) 
                _logger.info(f"Opportunity {self.name} auto-moved from {current_stage_name} to {next_stage.name}")
            else:
                break
        else:
             _logger.warning(f"Opportunity {self.name} stage automation hit max_loops. Possible infinite loop detected.")    

    def _check_needs_identification_complete(self):
        if not self.customer_need_line_ids:
            return False
        for line in self.customer_need_line_ids:
            if not (line.spare_name_id and line.epc and line.reference):
                return False
        return True

    def _check_vendor_sourcing_complete(self):
        if not self.customer_need_line_ids:
            return False
        for line in self.customer_need_line_ids:
            if not (line.cost and line.price and line.nature_of_the_part and line.vendor_company_id):
                return False
        return True    
    
    def action_send_proposal(self):
        self.ensure_one()
        default_lines = [(6, 0, self.customer_need_line_ids.ids)]
        wizard = self.env['crm.proposal.wizard'].create({
            'lead_id': self.id,
            'customer_name': self.partner_id.name if self.partner_id else (self.partner_name or self.name),
            'customer_phone': self.mobile or self.phone or '',
            'invoice_date': fields.Datetime.now(),
            'selected_line_ids': default_lines,
            'city': self.city,
            'state_id': self.state_id.id,
            'zip': self.zip,
            'country_id': self.country_id.id,
        })
        stage_name = 'Waiting for Response'
        next_stage = self.env['crm.stage'].search([('name', '=', stage_name)], limit=1)
        if next_stage:
            self.write({
                'stage_id': next_stage.id,
                'proposal_sent': True
            })
            _logger.info(f"Opportunity {self.name} moved to '{stage_name}' via Send Proposal button")
        return {
            'name': _('Generate Customer Proposal'),
            'type': 'ir.actions.act_window',
            'res_model': 'crm.proposal.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'context': {
                'is_first_proposal': True if self.proposal_generated_count == 0 else False
            }
        }

    def action_open_customer_needs_download_wizard(self):
        self.ensure_one()
        if not self.customer_need_line_ids:
            raise UserError(_('There are no customer needs to export for this opportunity.'))
        wizard = self.env['crm.customer.needs.download.wizard'].create({
            'lead_id': self.id,
        })
        return {
            'name': _('Download Customer Needs'),
            'type': 'ir.actions.act_window',
            'res_model': 'crm.customer.needs.download.wizard',
            'view_mode': 'form',
            'target': 'new',
            'res_id': wizard.id,
            'context': {'default_lead_id': self.id},
        }

    @api.depends('stage_id')
    def _compute_show_stage_buttons(self):
        """Show Call buttons only in 'Waiting for Response' stage"""
        for lead in self:
            stage_name = lead.stage_id.name if lead.stage_id else ''
            lead.show_stage_buttons = (stage_name == 'Waiting for Response')

    def action_call_1(self):
        """Toggles Call 1 state and resets overdue flag."""
        self.ensure_one()
        new_state = not self.call_1_done
        
        vals_to_write = {
            'call_1_done': new_state,
            'call_1_pressed_date': fields.Datetime.now() if new_state else False
            # is_overdue is now computed, will be recalculated automatically
        }
        self.write(vals_to_write)
        _logger.info(f"Call 1 Toggled to {new_state} for {self.name}.")
        return True

    def action_call_2(self):
        """Toggles Call 2 state and resets overdue flag."""
        self.ensure_one()
        new_state = not self.call_2_done
        
        vals_to_write = {
            'call_2_done': new_state,
            'call_2_pressed_date': fields.Datetime.now() if new_state else False
            # is_overdue is now computed, will be recalculated automatically
        }
        self.write(vals_to_write)
        _logger.info(f"Call 2 Toggled to {new_state} for {self.name}.")
        return True

    def action_call_3(self):
        """Toggles Call 3 state and resets overdue flag."""
        self.ensure_one()
        new_state = not self.call_3_done
        
        vals_to_write = {
            'call_3_done': new_state,
            'call_3_pressed_date': fields.Datetime.now() if new_state else False
            # is_overdue is now computed, will be recalculated automatically
        }
        self.write(vals_to_write)
        _logger.info(f"Call 3 Toggled to {new_state} for {self.name}.")
        return True

    @api.model
    def _cron_check_stage_timers(self):
        """
        Check all opportunities for stage time limits AND update card colors.
        Uses configurable settings when available, falls back to hardcoded values.
        """
        now = fields.Datetime.now()
        excluded_stage_names = ['Won', 'Lost', 'WON', 'LOST']
        excluded_stages = self.env['crm.stage'].search([('name', 'in', excluded_stage_names)])        
        opportunities = self.search([
            ('type', '=', 'opportunity'),
            ('stage_id', 'not in', excluded_stages.ids),
            ('stage_entry_date', '!=', False)
        ])        
        _logger.info(f"=== CRON JOB STARTED: Checking {len(opportunities)} opportunities ===")        
        opps_to_mark_overdue = self.env['crm.lead']        
        for opp in opportunities:
            opp._compute_card_color_state()  
            opp._compute_vendor_reminder_buttons()
            
            # Get stage configuration
            stage_config = self.env['crm.stage.config'].get_config_for_stage(opp.stage_id.id)
            is_opp_overdue = False
            
            if stage_config and stage_config.enable_timer and stage_config.show_warning:
                # Use configurable settings
                reference_date, time_limit = opp._get_stage_time_tracking_info()
                if reference_date and time_limit:
                    time_in_stage = now - reference_date
                    if time_in_stage >= time_limit:
                        is_opp_overdue = True
                        _logger.info(f"Marking {opp.name} as OVERDUE in stage {opp.stage_id.name} (configurable limit)")
            else:
                # Fallback to hardcoded logic
                stage_name = opp.stage_id.name if opp.stage_id else ''
                time_in_stage = now - opp.stage_entry_date
                
                if stage_name == 'New Lead' and time_in_stage >= timedelta(days=1):
                    is_opp_overdue = True
                    _logger.info(f"Marking {opp.name} as OVERDUE in stage {stage_name} (1 day)")
                elif stage_name == 'Needs Identification' and time_in_stage >= timedelta(days=2):
                    is_opp_overdue = True
                    _logger.info(f"Marking {opp.name} as OVERDUE in stage {stage_name} (2 days)")
                elif stage_name == 'Vendor Sourcing' and time_in_stage >= timedelta(days=1):
                    is_opp_overdue = True
                    _logger.info(f"Marking {opp.name} as OVERDUE in stage {stage_name} (1 day)")
                elif stage_name == 'Proposal Sent' and time_in_stage >= timedelta(days=1):
                    is_opp_overdue = True
                    _logger.info(f"Marking {opp.name} as OVERDUE in stage {stage_name} (1 day)")
                elif stage_name == 'Waiting for Response':
                    if not opp.call_1_done:
                        time_since_entry = now - opp.stage_entry_date
                        if time_since_entry >= timedelta(days=1):
                            is_opp_overdue = True
                            _logger.info(f"Marking {opp.name} as OVERDUE (Step 0: 1 day in stage, Call 1 not pressed)")
                    elif opp.call_1_done and not opp.call_2_done:
                        if opp.call_1_pressed_date:
                            time_since_call_1 = now - opp.call_1_pressed_date
                            if time_since_call_1 >= timedelta(days=1):
                                is_opp_overdue = True
                                _logger.info(f"Marking {opp.name} as OVERDUE (Step 1: 1 day after Call 1, Call 2 not pressed)")
                        else:
                            opp.write({'call_1_pressed_date': now})
                    elif opp.call_1_done and opp.call_2_done and not opp.call_3_done:
                        if opp.call_2_pressed_date:
                            time_since_call_2 = now - opp.call_2_pressed_date
                            if time_since_call_2 >= timedelta(days=2):
                                is_opp_overdue = True
                                _logger.info(f"Marking {opp.name} as OVERDUE (Step 2: 2 days after Call 2, Call 3 not pressed)")
                        else:
                            opp.write({'call_2_pressed_date': now})            
                    elif opp.call_1_done and opp.call_2_done and opp.call_3_done:
                        if opp.call_3_pressed_date:
                            time_since_call_3 = now - opp.call_3_pressed_date
                            if time_since_call_3 >= timedelta(days=3):
                                is_opp_overdue = True
                                _logger.info(f"Marking {opp.name} as OVERDUE (Step 3: 3 days after Call 3, no final action)")
                        else:
                            opp.write({'call_3_pressed_date': now})
            
            if is_opp_overdue and not opp.is_overdue:
                opps_to_mark_overdue |= opp                
        if opps_to_mark_overdue:
            opps_to_mark_overdue.write({'is_overdue': True})                
        _logger.info(f"=== CRON JOB COMPLETED: Updated colors for {len(opportunities)} opportunities, marked {len(opps_to_mark_overdue)} as overdue ===")

    def action_initialize_stage_timers(self):
        """
        Helper action to initialize stage_entry_date for existing opportunities
        that do not have it set yet, so that timers can work for old data.
        Can be called from a server action.
        """
        opportunities = self.search([
            ('type', '=', 'opportunity'),
            ('stage_entry_date', '=', False),
        ])
        for opp in opportunities:
            # fallback to create_date, otherwise use current time
            opp.stage_entry_date = opp.create_date or fields.Datetime.now()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Stage Timers Initialized'),
                'message': _('Stage entry date has been set for %s opportunities.') % len(opportunities),
                'type': 'success',
                'sticky': False,
            }
        }

    @api.model
    def _cron_check_stale_opportunities(self):
        three_days_ago = fields.Datetime.now() - timedelta(hours=8)
        excluded_stage_names = ['WON', 'Won', 'Lost', 'LOST']
        excluded_stages = self.env['crm.stage'].search([('name', 'in', excluded_stage_names)])
        domain = [
            ('type', '=', 'opportunity'),
            ('stage_entry_date', '<=', three_days_ago),
            ('stage_id', 'not in', excluded_stages.ids)
        ]
        stale_opportunities = self.search(domain)
        for opp in stale_opportunities:
            self._send_stale_notification(opp)
            _logger.info(f"Notification sent for stale opportunity {opp.name} (ID: {opp.id})")

    def _send_stale_notification(self, lead):
        """
        Send a notification or schedule an activity for the salesperson
        when an opportunity becomes stale.
        """
        if lead.user_id:
            lead.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=lead.user_id.id,
                summary=_('Stale Opportunity Warning'),
                note=_('This opportunity has been inactive for a while. Please take action.')
            )

    @api.model
    def action_run_stage_automation(self):
        """
        Server Action method to recalculate stages for all open opportunities.
        This function is called manually from an 'ir.actions.server'.
        """
        import logging
        from odoo.tools.translate import _
        _logger = logging.getLogger(__name__)

        _logger.info("Starting 'action_run_stage_automation' server action...")

        excluded_stages = self.env['crm.stage'].search([
            '|', ('is_won', '=', True), 
            ('name', 'in', ['Lost', 'LOST', 'Waiting for Response'])
        ])
        excluded_stage_ids = excluded_stages.ids
        all_open_opps = self.env['crm.lead'].search([
            ('type', '=', 'opportunity'),
            ('stage_id', 'not in', excluded_stage_ids)
        ])

        if not all_open_opps:
            message = _('No open opportunities were found to check.')
            title = _('No Action Needed')
            msg_type = 'info'
        else:
            _logger.info(f"Found {len(all_open_opps)} opportunities to check...")
            max_loops = 5
            total_moved = 0
            for i in range(max_loops):
                moved_in_this_pass = 0
                opps_in_play = all_open_opps.filtered(
                    lambda o: o.exists() and o.stage_id.id not in excluded_stage_ids
                )
                if not opps_in_play:
                    _logger.info("Loop finished: All opportunities are in a final stage.")
                    break
                for opp in opps_in_play:
                    old_stage_id = opp.stage_id.id
                    opp._check_and_move_stage() 
                    if opp.stage_id.id != old_stage_id:
                        moved_in_this_pass += 1
                
                total_moved += moved_in_this_pass
                _logger.info(f"Automation Pass {i+1}: Moved {moved_in_this_pass} opportunities.")
                if moved_in_this_pass == 0:
                    _logger.info("Loop finished: No more moves in this pass.")
                    break
            message = _('Checked %s opportunities and performed %s stage moves.') % (len(all_open_opps), total_moved)
            title = _('Automation Complete')
            msg_type = 'success'
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': title,
                'message': message,
                'type': msg_type,
                'sticky': False,
            }
        }

    def action_set_won(self):
        won_stage = self.env['crm.stage'].search([('name', '=ilike', 'Won')], limit=1)

        if not won_stage:
            raise UserError(_("The stage named 'Won' could not be found. Please create it to use this button."))
        self.action_unarchive()
        self.write({
            'stage_id': won_stage.id,
            'probability': 100
        })
        return True

    def action_set_lost(self, **additional_values):
        lost_stage = self.env['crm.stage'].search([('name', '=ilike', 'Lost')], limit=1)
        if not lost_stage:
            raise UserError(_("The stage named 'Lost' could not be found. Please create it to use this button."))
        vals_to_write = {
            'stage_id': lost_stage.id,
            'probability': 0,
            'active': False
        }
        if additional_values:
            vals_to_write.update(additional_values)
        return self.write(vals_to_write)   

    @api.model
    def _cron_update_card_colors(self):
        """Update card colors for all opportunities hourly"""
        opportunities = self.search([
            ('type', '=', 'opportunity'),
            ('stage_id.name', 'not in', ['Won', 'Lost', 'WON', 'LOST'])
        ])        
        _logger.info(f"?? CRON: Updating card colors for {len(opportunities)} opportunities")        
        for opp in opportunities:
            opp._compute_card_color_state()        
        _logger.info("? CRON: Card colors update completed")     

    @api.model
    def _cron_update_kanban_colors(self):
        """Update card colors for all opportunities every 5 minutes"""
        opportunities = self.search([
            ('type', '=', 'opportunity'),
            ('stage_id.name', 'not in', ['Won', 'Lost', 'WON', 'LOST'])
        ])        
        _logger.info(f"?? CRON: Updating card colors for {len(opportunities)} opportunities")        
        for opp in opportunities:
            opp._compute_card_color_state()        
        _logger.info("? CRON: Card colors update completed") 

    def action_refresh_card_colors(self):
        """Action to manually refresh card colors"""
        opportunities = self.search([('type', '=', 'opportunity')])
        count = 0
        for opp in opportunities:
            opp._compute_card_color_state()
            count += 1        
        _logger.info(f"?? Manually refreshed card colors for {count} opportunities")        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Card Colors Refreshed',
                'message': f'Successfully updated colors for {count} opportunities',
                'type': 'success',
                'sticky': False,
            }
        }

    @api.model
    def _cron_refresh_kanban_colors(self):
        """Cron to refresh kanban colors every 2 minutes"""
        opportunities = self.search([
            ('type', '=', 'opportunity'),
            ('stage_id.name', 'not in', ['Won', 'Lost', 'WON', 'LOST'])
        ])
        
        _logger.info(f"?? CRON: Refreshing card colors for {len(opportunities)} opportunities")
        
        for opp in opportunities:
            opp._compute_card_color_state()
        
        _logger.info("? CRON: Card colors refresh completed")               

    def action_update_database_colors(self):
        """Force update all color states in database"""
        opportunities = self.search([('type', '=', 'opportunity')])
        
        _logger.info("=== ?? FORCING DATABASE COLOR UPDATE ===")
        
        updated_count = 0
        for opp in opportunities:
            old_state = opp.card_color_state
            opp._compute_card_color_state()
            if opp.card_color_state != old_state:
                updated_count += 1
                _logger.info(f"?? Database: {opp.name} -> {opp.card_color_state}")
        self.env.cr.commit()
        
        _logger.info(f"? Database: Updated {updated_count} opportunities")
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Database Colors Updated',
                'message': f'Updated {updated_count} opportunities in database. Please refresh page.',
                'type': 'success',
                'sticky': True,
            }
        }
    
    def _update_result_with_colors(self, result, fields=None):
        """Helper method to update result with computed color values - optimized for performance"""
        if not result:
            return
        
        record_ids = [r['id'] for r in result]
        if not record_ids:
            return
        
        # Check if we need to compute colors at all
        needs_colors = fields is None or any(f in ['is_overdue', 'card_color_state', 'card_color_code', 'custom_colors_json'] for f in (fields or []))
        if not needs_colors:
            return
        
        records = self.browse(record_ids)
        # Filter to opportunities only
        opportunities = records.filtered(lambda r: r.type == 'opportunity')
        if not opportunities:
            return
        
        # Only compute stored fields if they're not already in result or need updating
        needs_stored_fields = fields is None or any(f in ['is_overdue', 'card_color_state'] for f in (fields or []))
        if needs_stored_fields:
            # Batch compute all stored fields first (only if needed)
            opportunities._compute_is_overdue()
            opportunities._compute_card_color_state()
        
        # Load all stage configs in a single query to avoid N+1 problem
        stage_ids = list(set(opportunities.mapped('stage_id').ids))  # Remove duplicates
        stage_configs = {}
        if stage_ids:
            configs = self.env['crm.stage.config'].search([
                ('stage_id', 'in', stage_ids),
                ('active', '=', True)
            ])
            stage_configs = {config.stage_id.id: config for config in configs}
        
        # Only compute non-stored fields if needed
        needs_non_stored = fields is None or any(f in ['card_color_code', 'custom_colors_json'] for f in (fields or []))
        if needs_non_stored:
            # Batch compute card_color_code and custom_colors_json for all opportunities at once
            opportunities.invalidate_recordset(['card_color_code', 'custom_colors_json'])
            opportunities._compute_card_color_code()
            opportunities._compute_custom_colors_json()
        
        # Create mappings for quick lookup
        opp_dict = {opp.id: opp for opp in opportunities}
        default_json = '{"yellow":"#FFC107","orange":"#FF9800","red":"#F44336","yellow_threshold":50.0,"orange_threshold":75.0,"red_threshold":100.0}'
        
        # Update result records efficiently
        for record in result:
            opp = opp_dict.get(record['id'])
            if not opp:
                continue
            
            # Update fields only if needed
            if fields is None or 'is_overdue' in fields:
                record['is_overdue'] = opp.is_overdue
            if fields is None or 'card_color_state' in fields:
                record['card_color_state'] = opp.card_color_state or False
            if fields is None or 'card_color_code' in fields:
                record['card_color_code'] = opp.card_color_code or ''
            if fields is None or 'custom_colors_json' in fields:
                record['custom_colors_json'] = opp.custom_colors_json or default_json
    
    @api.model
    def search_read(self, domain=None, fields=None, offset=0, limit=None, order=None):
        """Override search_read to force color computation before returning records"""
        result = super(CRMLead, self).search_read(domain, fields, offset, limit, order)
        self._update_result_with_colors(result, fields)
        return result
    
    @api.model
    @api.readonly
    def web_search_read(self, domain, specification, offset=0, limit=None, order=None, count_limit=None):
        """Override web_search_read to force color computation before returning records (used by Kanban view)"""
        # Ensure card_color_code and custom_colors_json are in specification so they get sent to frontend
        if specification is not None:
            specification = specification.copy()
            if 'card_color_code' not in specification:
                specification['card_color_code'] = {}
            if 'custom_colors_json' not in specification:
                specification['custom_colors_json'] = {}
        
        result = super(CRMLead, self).web_search_read(domain, specification, offset, limit, order, count_limit)
        # web_search_read returns a dict with 'length' and 'records' keys
        if isinstance(result, dict) and 'records' in result:
            # specification is a dict with field names as keys
            fields_list = list(specification.keys()) if specification else None
            self._update_result_with_colors(result['records'], fields_list)
        return result
    
    @api.model
    def force_update_all_colors(self):
        """Force update colors for ALL opportunities including old ones"""
        _logger.info("?? Starting FORCE color update for all opportunities...")        
        excluded_stages = self.env['crm.stage'].search([
            ('name', 'in', ['Won', 'Lost', 'WON', 'LOST'])
        ])        
        all_opportunities = self.search([
            ('type', '=', 'opportunity'),
            ('stage_id', 'not in', excluded_stages.ids)
        ])        
        _logger.info(f"?? Found {len(all_opportunities)} opportunities to update")        
        updated_count = 0
        for opp in all_opportunities:
            old_color = opp.card_color_state            
            opp.invalidate_recordset(['card_color_state'])
            opp._compute_card_color_state()            
            if opp.card_color_state != old_color:
                super(CRMLead, opp).write({'card_color_state': opp.card_color_state})
                updated_count += 1
                _logger.info(f"? Updated {opp.name}: {old_color or 'None'} -> {opp.card_color_state}")        
        self.env.cr.commit()        
        _logger.info(f"?? Force update completed: {updated_count}/{len(all_opportunities)} opportunities updated")        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': '? Color Update Complete',
                'message': f'Updated {updated_count} out of {len(all_opportunities)} opportunities. Please refresh (F5).',
                'type': 'success',
                'sticky': True,
            }
        }    
    
    @api.depends('stage_id', 'vendor_reminder_1_pressed_date', 'vendor_reminder_2_pressed_date', 'vendor_reminder_1_activity_done')
    def _compute_vendor_reminder_buttons(self):
        """
        Computes the visibility of the 2-step vendor reminder buttons
        based on the stage and activity status.
        If Reminder 01 activity is done/canceled, Reminder 02 opens immediately.
        """
        vendor_sourcing_stage = self.env['crm.stage'].search([('name', '=', 'Vendor Sourcing')], limit=1)        
        for lead in self:
            lead.show_vendor_reminder_1 = False
            lead.show_vendor_reminder_1_locked = False
            lead.show_vendor_reminder_2 = False
            lead.show_vendor_reminder_2_locked = False            
            if not vendor_sourcing_stage or lead.stage_id != vendor_sourcing_stage:
                continue
            
            if not lead.vendor_reminder_1_pressed_date:
                lead.show_vendor_reminder_1 = True        
            elif lead.vendor_reminder_1_pressed_date and not lead.vendor_reminder_2_pressed_date:
                if lead.vendor_reminder_1_activity_done:
                    # Reminder 01 activity is done/canceled, show Reminder 02 immediately
                    lead.show_vendor_reminder_1_locked = True
                    lead.show_vendor_reminder_2 = True
                else:
                    # Reminder 01 activity still active, show locked
                    lead.show_vendor_reminder_1_locked = True
            elif lead.vendor_reminder_1_pressed_date and lead.vendor_reminder_2_pressed_date:
                lead.show_vendor_reminder_2_locked = True    
                 
    def action_cancel_vendor_reminder_1(self):
        """ 
        Resets the first reminder, allowing the user to click it again.
        This is to fix the "cancel popup" logical error.
        """
        self.ensure_one()
        self.write({
            'vendor_reminder_1_pressed_date': False,
            'vendor_reminder_1_activity_done': False
        })
        
    def action_cancel_vendor_reminder_2(self):
        """ 
        Resets the second reminder.
        """
        self.ensure_one()
        self.write({
            'vendor_reminder_2_pressed_date': False
        })    

    def action_open_resend_wizard(self):
        self.ensure_one()
        return {
            'name': _('Resend Proposal Options'),
            'type': 'ir.actions.act_window',
            'res_model': 'crm.resend.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_lead_id': self.id,
                'active_id': self.id,
                'active_model': 'crm.lead'
            }
        }
    
    def action_restart_stage_timer(self):
        """
        Restart the stage timer by resetting stage_entry_date to current time.
        This allows users to manually reset the timer for an opportunity.
        """
        self.ensure_one()
        self.write({
            'stage_entry_date': fields.Datetime.now(),
            'is_overdue': False,
            'call_1_done': False,
            'call_2_done': False,
            'call_3_done': False,
            'call_1_pressed_date': False,
            'call_2_pressed_date': False,
            'call_3_pressed_date': False,
        })
        self._compute_card_color_state()
        _logger.info(f"Stage timer restarted for opportunity {self.name}")
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Timer Restarted'),
                'message': _('Stage timer has been restarted for %s') % self.name,
                'type': 'success',
                'sticky': False,
            }
        }
    
    def action_stop_stage_timer(self):
        """
        Stop the stage timer by clearing stage_entry_date.
        This disables timer tracking for this opportunity.
        """
        self.ensure_one()
        self.write({
            'stage_entry_date': False,
            'is_overdue': False,
        })
        self._compute_card_color_state()
        _logger.info(f"Stage timer stopped for opportunity {self.name}")
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Timer Stopped'),
                'message': _('Stage timer has been stopped for %s') % self.name,
                'type': 'info',
                'sticky': False,
            }
        }        