from odoo import models, fields

class AccountMove(models.Model):
    _inherit = 'account.move'
    selected_customer_car_id = fields.Many2one(
        'customer.car', 
        string='Customer Car',
        domain="[('partner_id', '=', partner_id)]",
        readonly=True
    )
    car_name = fields.Char(related='selected_customer_car_id.name', store=True, string='Car Name')
    # car_partner = fields.Many2one(related='selected_customer_car_id.partner_id', store=True, string='Car Owner')
    car_brand = fields.Many2one(related='selected_customer_car_id.brand_id', store=True, string="Car Brand")
    car_model = fields.Many2one(related='selected_customer_car_id.model_id', store=True, string="Car Model")
    car_year = fields.Selection(related='selected_customer_car_id.year', store=True, string="Car Year")
    car_engine = fields.Many2one(related='selected_customer_car_id.engine_id', store=True, string="Car Engine")
    car_fuel_type = fields.Selection(related='selected_customer_car_id.fuel_type', store=True, string="Car Fuel Type")
    car_vin = fields.Char(related='selected_customer_car_id.vin', store=True, string="Car VIN")
    #car_license_plate = fields.Char(related='selected_customer_car_id.license_plate', store=True, string="Car License Plate")