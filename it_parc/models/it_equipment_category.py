from odoo import fields, models


class ItEquipmentCategory(models.Model):
    _name = 'it.equipment.category'
    _description = "Catégorie d'équipement informatique"
    _order = 'name'

    name = fields.Char(string="Catégorie", required=True)
    code = fields.Char(string="Code")
    description = fields.Text(string="Description")
    equipment_ids = fields.One2many(
        'it.equipment', 'category_id', string="Équipements")
    equipment_count = fields.Integer(
        string="Nombre d'équipements", compute='_compute_equipment_count')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', "La catégorie doit être unique."),
    ]

    def _compute_equipment_count(self):
        data = self.env['it.equipment']._read_group(
            [('category_id', 'in', self.ids)],
            groupby=['category_id'], aggregates=['__count'])
        mapped = {cat.id: count for cat, count in data}
        for category in self:
            category.equipment_count = mapped.get(category.id, 0)
