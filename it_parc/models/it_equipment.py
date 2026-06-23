from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ItEquipment(models.Model):
    _name = 'it.equipment'
    _description = "Équipement informatique"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'code desc'

    name = fields.Char(
        string="Désignation", required=True, tracking=True)
    code = fields.Char(
        string="Référence", required=True, copy=False, readonly=True,
        index=True, default=lambda self: _('Nouveau'))
    active = fields.Boolean(default=True)

    category_id = fields.Many2one(
        'it.equipment.category', string="Catégorie", tracking=True)
    serial_number = fields.Char(
        string="Numéro de série", copy=False, tracking=True, index=True)
    brand = fields.Char(string="Marque")
    model_name = fields.Char(string="Modèle")
    specs = fields.Text(string="Caractéristiques techniques")

    site = fields.Selection([
        ('abidjan_1', "Abidjan - Site 1"),
        ('abidjan_2', "Abidjan - Site 2"),
        ('bouake', "Antenne de Bouaké"),
    ], string="Localisation", default='abidjan_1', tracking=True)

    state = fields.Selection([
        ('draft', "Brouillon"),
        ('assigned', "Affecté"),
        ('maintenance', "En maintenance"),
        ('retired', "Retiré"),
    ], string="État", default='draft', required=True, tracking=True,
        group_expand='_group_expand_states')

    # --- Acquisition / garantie ---
    currency_id = fields.Many2one(
        'res.currency', string="Devise",
        default=lambda self: self.env.company.currency_id)
    purchase_value = fields.Monetary(
        string="Valeur d'achat", currency_field='currency_id', tracking=True)
    purchase_date = fields.Date(string="Date d'achat", tracking=True)
    warranty_end_date = fields.Date(
        string="Fin de garantie", tracking=True)
    warranty_days_left = fields.Integer(
        string="Jours de garantie restants",
        compute='_compute_warranty_days_left', store=True)
    warranty_state = fields.Selection([
        ('valid', "Sous garantie"),
        ('expiring', "Bientôt expirée"),
        ('expired', "Expirée"),
        ('none', "Non renseignée"),
    ], string="Statut garantie", compute='_compute_warranty_days_left',
        store=True)

    supplier_id = fields.Many2one(
        'res.partner', string="Fournisseur",
        domain="[('is_company', '=', True)]")

    # --- Affectation ---
    employee_id = fields.Many2one(
        'hr.employee', string="Employé affecté", tracking=True)
    department_id = fields.Many2one(
        'hr.department', string="Département", tracking=True)
    assignment_date = fields.Date(string="Date d'affectation", tracking=True)

    assignment_ids = fields.One2many(
        'it.assignment', 'equipment_id', string="Historique des affectations")
    assignment_count = fields.Integer(
        compute='_compute_counts', string="Nb affectations")

    # --- Maintenance ---
    intervention_ids = fields.One2many(
        'it.intervention', 'equipment_id', string="Interventions")
    intervention_count = fields.Integer(
        compute='_compute_counts', string="Nb interventions")
    maintenance_cost_total = fields.Monetary(
        string="Coût total maintenance", currency_field='currency_id',
        compute='_compute_maintenance_cost', store=True)

    # --- Maintenance préventive récurrente ---
    preventive_enabled = fields.Boolean(
        string="Maintenance préventive planifiée", default=False)
    preventive_interval = fields.Integer(
        string="Périodicité", default=6)
    preventive_interval_unit = fields.Selection([
        ('days', "Jours"),
        ('weeks', "Semaines"),
        ('months', "Mois"),
    ], string="Unité", default='months')
    last_preventive_date = fields.Date(string="Dernière préventive")
    next_preventive_date = fields.Date(
        string="Prochaine préventive", compute='_compute_next_preventive',
        store=True)

    # --- Contrats ---
    contract_ids = fields.Many2many(
        'it.contract', string="Contrats", relation='it_contract_equipment_rel',
        column1='equipment_id', column2='contract_id')

    color = fields.Integer(string="Couleur")

    @api.model
    def _group_expand_states(self, states, domain):
        return [key for key, _label in type(self).state.selection]

    @api.depends('warranty_end_date')
    def _compute_warranty_days_left(self):
        today = fields.Date.context_today(self)
        threshold = self._get_alert_delay()
        for equipment in self:
            if not equipment.warranty_end_date:
                equipment.warranty_days_left = 0
                equipment.warranty_state = 'none'
                continue
            delta = (equipment.warranty_end_date - today).days
            equipment.warranty_days_left = delta
            if delta < 0:
                equipment.warranty_state = 'expired'
            elif delta <= threshold:
                equipment.warranty_state = 'expiring'
            else:
                equipment.warranty_state = 'valid'

    @api.depends('intervention_ids', 'assignment_ids')
    def _compute_counts(self):
        for equipment in self:
            equipment.assignment_count = len(equipment.assignment_ids)
            equipment.intervention_count = len(equipment.intervention_ids)

    @api.depends('intervention_ids.cost')
    def _compute_maintenance_cost(self):
        for equipment in self:
            equipment.maintenance_cost_total = sum(
                equipment.intervention_ids.mapped('cost'))

    @api.depends('preventive_enabled', 'preventive_interval',
                 'preventive_interval_unit', 'last_preventive_date',
                 'purchase_date')
    def _compute_next_preventive(self):
        for equipment in self:
            if not equipment.preventive_enabled or not equipment.preventive_interval:
                equipment.next_preventive_date = False
                continue
            base = (equipment.last_preventive_date or equipment.purchase_date
                    or fields.Date.context_today(self))
            equipment.next_preventive_date = base + relativedelta(
                **{equipment.preventive_interval_unit: equipment.preventive_interval})

    @api.model
    def _cron_generate_preventive(self):
        """Tâche planifiée : crée les interventions préventives dues."""
        today = fields.Date.context_today(self)
        due = self.search([
            ('preventive_enabled', '=', True),
            ('state', '!=', 'retired'),
            ('next_preventive_date', '!=', False),
            ('next_preventive_date', '<=', today),
        ])
        Intervention = self.env['it.intervention']
        count = 0
        for equipment in due:
            Intervention.create({
                'equipment_id': equipment.id,
                'intervention_type': 'preventive',
                'date_start': fields.Datetime.now(),
                'state': 'planned',
                'report': _("<p>Maintenance préventive générée "
                            "automatiquement (périodicité).</p>"),
            })
            # Repositionne la prochaine échéance.
            equipment.last_preventive_date = today
            count += 1
        return count

    @api.model
    def _get_alert_delay(self):
        """Délai (jours) avant échéance pour déclencher une alerte."""
        value = self.env['ir.config_parameter'].sudo().get_param(
            'it_parc.alert_delay_days', default='30')
        try:
            return int(value)
        except (TypeError, ValueError):
            return 30

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('code') or vals['code'] == _('Nouveau'):
                vals['code'] = self.env['ir.sequence'].next_by_code(
                    'it.equipment') or _('Nouveau')
        return super().create(vals_list)

    # --- Workflow ---
    def action_assign(self):
        for equipment in self:
            if not equipment.employee_id:
                raise UserError(_(
                    "Veuillez renseigner un employé avant d'affecter "
                    "l'équipement « %s ».", equipment.name))
            equipment._register_assignment()
            equipment.state = 'assigned'

    def action_set_maintenance(self):
        self.write({'state': 'maintenance'})

    def action_retire(self):
        for equipment in self:
            equipment.assignment_ids.filtered(
                lambda a: not a.date_end).write(
                {'date_end': fields.Date.context_today(self)})
        self.write({
            'state': 'retired',
            'employee_id': False,
            'department_id': False,
        })

    def action_reset_draft(self):
        self.write({'state': 'draft'})

    def _register_assignment(self):
        """Crée une ligne d'historique pour l'affectation courante."""
        self.ensure_one()
        # Clôture l'affectation ouverte précédente le cas échéant.
        self.assignment_ids.filtered(lambda a: not a.date_end).write(
            {'date_end': fields.Date.context_today(self)})
        self.env['it.assignment'].create({
            'equipment_id': self.id,
            'employee_id': self.employee_id.id,
            'department_id': self.department_id.id,
            'date_start': self.assignment_date or fields.Date.context_today(self),
            'reason': _("Affectation initiale"),
        })

    # --- Actions intelligentes ---
    def action_open_reassign_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Réaffecter l'équipement"),
            'res_model': 'it.reassign.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_equipment_id': self.id},
        }

    def action_view_interventions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Interventions"),
            'res_model': 'it.intervention',
            'view_mode': 'list,form,calendar',
            'domain': [('equipment_id', '=', self.id)],
            'context': {'default_equipment_id': self.id},
        }

    def action_view_assignments(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Historique des affectations"),
            'res_model': 'it.assignment',
            'view_mode': 'list,form',
            'domain': [('equipment_id', '=', self.id)],
            'context': {'default_equipment_id': self.id},
        }
