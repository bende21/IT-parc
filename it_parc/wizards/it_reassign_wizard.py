from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ItReassignWizard(models.TransientModel):
    _name = 'it.reassign.wizard'
    _description = "Assistant de réaffectation d'équipement"

    equipment_id = fields.Many2one(
        'it.equipment', string="Équipement", required=True)
    current_employee_id = fields.Many2one(
        related='equipment_id.employee_id', string="Employé actuel")
    current_department_id = fields.Many2one(
        related='equipment_id.department_id', string="Département actuel")

    new_employee_id = fields.Many2one(
        'hr.employee', string="Nouvel employé", required=True)
    new_department_id = fields.Many2one(
        'hr.department', string="Nouveau département")
    date = fields.Date(
        string="Date d'effet", required=True,
        default=fields.Date.context_today)
    reason = fields.Char(string="Motif", required=True)

    @api.onchange('new_employee_id')
    def _onchange_new_employee(self):
        if self.new_employee_id and self.new_employee_id.department_id:
            self.new_department_id = self.new_employee_id.department_id

    def action_confirm(self):
        self.ensure_one()
        equipment = self.equipment_id
        if (self.new_employee_id == equipment.employee_id and
                self.new_department_id == equipment.department_id):
            raise UserError(_(
                "Le nouvel employé et le département sont identiques à "
                "l'affectation actuelle."))

        # Clôture l'affectation ouverte.
        equipment.assignment_ids.filtered(lambda a: not a.date_end).write(
            {'date_end': self.date})

        # Crée la nouvelle ligne d'historique.
        self.env['it.assignment'].create({
            'equipment_id': equipment.id,
            'employee_id': self.new_employee_id.id,
            'department_id': self.new_department_id.id,
            'date_start': self.date,
            'reason': self.reason,
        })

        equipment.write({
            'employee_id': self.new_employee_id.id,
            'department_id': self.new_department_id.id,
            'assignment_date': self.date,
            'state': 'assigned',
        })
        equipment.message_post(body=_(
            "Réaffecté à %(emp)s (%(dep)s) — Motif : %(reason)s",
            emp=self.new_employee_id.name,
            dep=self.new_department_id.name or '—',
            reason=self.reason))
        return {'type': 'ir.actions.act_window_close'}
