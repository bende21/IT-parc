from odoo import api, fields, models, _


class ItContract(models.Model):
    _name = 'it.contract'
    _description = "Contrat fournisseur"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_end'

    name = fields.Char(string="Référence du contrat", required=True,
                       tracking=True)
    partner_id = fields.Many2one(
        'res.partner', string="Fournisseur", required=True,
        domain="[('is_company', '=', True)]", tracking=True)
    contract_type = fields.Selection([
        ('maintenance', "Maintenance"),
        ('license', "Licence"),
    ], string="Type", default='maintenance', required=True, tracking=True)

    date_start = fields.Date(string="Début de validité", required=True,
                             tracking=True)
    date_end = fields.Date(string="Fin de validité", required=True,
                           tracking=True)

    currency_id = fields.Many2one(
        'res.currency', string="Devise",
        default=lambda self: self.env.company.currency_id)
    amount = fields.Monetary(
        string="Montant", currency_field='currency_id', tracking=True)

    equipment_ids = fields.Many2many(
        'it.equipment', string="Équipements couverts",
        relation='it_contract_equipment_rel',
        column1='contract_id', column2='equipment_id')
    equipment_count = fields.Integer(
        compute='_compute_equipment_count', string="Nb équipements")

    days_left = fields.Integer(
        string="Jours restants", compute='_compute_days_left', store=True)
    state = fields.Selection([
        ('valid', "En cours"),
        ('expiring', "Expire bientôt"),
        ('expired', "Expiré"),
    ], string="Statut", compute='_compute_days_left', store=True, tracking=True)
    renewed = fields.Boolean(string="Renouvelé", default=False, copy=False)

    @api.depends('equipment_ids')
    def _compute_equipment_count(self):
        for rec in self:
            rec.equipment_count = len(rec.equipment_ids)

    @api.depends('date_end')
    def _compute_days_left(self):
        today = fields.Date.context_today(self)
        threshold = self.env['it.equipment']._get_alert_delay()
        for rec in self:
            if rec.date_end:
                delta = (rec.date_end - today).days
                rec.days_left = delta
                if delta < 0:
                    rec.state = 'expired'
                elif delta <= threshold:
                    rec.state = 'expiring'
                else:
                    rec.state = 'valid'
            else:
                rec.days_left = 0
                rec.state = 'valid'

    def action_open_renew_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Renouveler le contrat"),
            'res_model': 'it.contract.renew.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_contract_id': self.id},
        }
