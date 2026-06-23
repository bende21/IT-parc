from odoo import api, fields, models, _


class ItIntervention(models.Model):
    _name = 'it.intervention'
    _description = "Intervention de maintenance"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_start desc, id desc'

    name = fields.Char(
        string="Référence", required=True, copy=False, readonly=True,
        default=lambda self: _('Nouveau'))
    equipment_id = fields.Many2one(
        'it.equipment', string="Équipement", required=True,
        ondelete='cascade', index=True, tracking=True)
    intervention_type = fields.Selection([
        ('corrective', "Corrective"),
        ('preventive', "Préventive"),
    ], string="Type", default='corrective', required=True, tracking=True)
    technician_id = fields.Many2one(
        'res.users', string="Technicien",
        default=lambda self: self.env.user, tracking=True)

    date_start = fields.Datetime(
        string="Début", required=True, default=fields.Datetime.now,
        tracking=True)
    date_end = fields.Datetime(string="Fin", tracking=True)
    duration = fields.Float(
        string="Durée (h)", compute='_compute_duration', store=True,
        help="Durée calculée automatiquement entre le début et la fin.")

    currency_id = fields.Many2one(
        'res.currency', string="Devise",
        default=lambda self: self.env.company.currency_id)
    cost = fields.Monetary(
        string="Coût", currency_field='currency_id', tracking=True)
    report = fields.Html(string="Rapport d'intervention")

    state = fields.Selection([
        ('planned', "Planifiée"),
        ('in_progress', "En cours"),
        ('done', "Terminée"),
    ], string="État", default='planned', required=True, tracking=True)

    department_id = fields.Many2one(
        related='equipment_id.department_id', string="Département", store=True)

    @api.depends('date_start', 'date_end')
    def _compute_duration(self):
        for rec in self:
            if rec.date_start and rec.date_end and rec.date_end >= rec.date_start:
                delta = rec.date_end - rec.date_start
                rec.duration = delta.total_seconds() / 3600.0
            else:
                rec.duration = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == _('Nouveau'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'it.intervention') or _('Nouveau')
        records = super().create(vals_list)
        # Une intervention déjà en cours bascule l'équipement en maintenance.
        records.filtered(lambda r: r.state == 'in_progress').mapped(
            'equipment_id').filtered(
            lambda e: e.state == 'assigned').write({'state': 'maintenance'})
        return records

    def action_start(self):
        self.write({'state': 'in_progress'})
        self.mapped('equipment_id').filtered(
            lambda e: e.state == 'assigned').write({'state': 'maintenance'})

    def action_done(self):
        for rec in self:
            if not rec.date_end:
                rec.date_end = fields.Datetime.now()
            rec.state = 'done'
            # Met à jour la date de dernière préventive de l'équipement.
            if rec.intervention_type == 'preventive' and rec.date_end:
                rec.equipment_id.last_preventive_date = rec.date_end.date()
            # Si plus aucune intervention en cours, on remet l'équipement
            # dans l'état affecté (s'il a un employé) sinon brouillon.
            equipment = rec.equipment_id
            open_left = equipment.intervention_ids.filtered(
                lambda i: i.state != 'done' and i.id != rec.id)
            if not open_left and equipment.state == 'maintenance':
                equipment.state = 'assigned' if equipment.employee_id else 'draft'
