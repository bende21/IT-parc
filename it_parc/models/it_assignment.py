from odoo import api, fields, models


class ItAssignment(models.Model):
    _name = 'it.assignment'
    _description = "Affectation d'équipement"
    _order = 'date_start desc, id desc'

    equipment_id = fields.Many2one(
        'it.equipment', string="Équipement", required=True,
        ondelete='cascade', index=True)
    employee_id = fields.Many2one('hr.employee', string="Employé")
    department_id = fields.Many2one('hr.department', string="Département")
    date_start = fields.Date(
        string="Du", required=True, default=fields.Date.context_today)
    date_end = fields.Date(string="Au")
    duration_days = fields.Integer(
        string="Durée (jours)", compute='_compute_duration_days', store=True)
    reason = fields.Char(string="Motif")
    active = fields.Boolean(default=True)

    @api.depends('date_start', 'date_end')
    def _compute_duration_days(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.date_start:
                end = rec.date_end or today
                rec.duration_days = (end - rec.date_start).days
            else:
                rec.duration_days = 0

    @api.depends('equipment_id', 'employee_id')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = "%s → %s" % (
                rec.equipment_id.name or '',
                rec.employee_id.name or '—')
