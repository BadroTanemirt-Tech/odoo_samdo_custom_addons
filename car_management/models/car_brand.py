from odoo import models, fields, api
from odoo.exceptions import AccessError
class CarBrand(models.Model):
    _name = 'car.brand'
    _description = 'Car Brand'
    _rec_name = 'name'
    _order = 'name'
    name = fields.Char(string='Brand Name', required=True)
    code = fields.Char(string='Brand Code')
    description = fields.Text(string='Description')
    import_brand_id = fields.Boolean(default=False)
    active = fields.Boolean(default=True)


    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.user.has_group('car_management.group_car_management_manager'):
            raise AccessError("Only users with the 'Car Management Manager' role can create car brands.")
        return super(CarBrand, self).create(vals_list)