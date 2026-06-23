from odoo import fields, models, _
from odoo.exceptions import UserError


class ItMaintenanceReportWizard(models.TransientModel):
    _name = 'it.maintenance.report.wizard'
    _description = "Assistant rapport des maintenances par période"

    date_from = fields.Date(
        string="Du", required=True,
        default=lambda self: fields.Date.context_today(self).replace(
            month=1, day=1))
    date_to = fields.Date(
        string="Au", required=True, default=fields.Date.context_today)
    department_id = fields.Many2one('hr.department', string="Département")
    category_id = fields.Many2one(
        'it.equipment.category', string="Catégorie")

    def action_print(self):
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError(_("La date de début doit précéder la date de fin."))

        domain = [
            ('date_start', '>=', fields.Datetime.to_datetime(self.date_from)),
            ('date_start', '<=', fields.Datetime.to_datetime(self.date_to).replace(
                hour=23, minute=59, second=59)),
        ]
        if self.department_id:
            domain.append(('equipment_id.department_id', '=', self.department_id.id))
        if self.category_id:
            domain.append(('equipment_id.category_id', '=', self.category_id.id))

        interventions = self.env['it.intervention'].search(domain)
        equipments = interventions.mapped('equipment_id')
        if not equipments:
            raise UserError(_(
                "Aucune intervention ne correspond aux critères choisis."))

        data = {
            'date_from': fields.Date.to_string(self.date_from),
            'date_to': fields.Date.to_string(self.date_to),
            'department_id': self.department_id.id,
            'category_id': self.category_id.id,
        }
        return self.env.ref('it_parc.action_report_it_maintenance').report_action(
            equipments, data=data)
