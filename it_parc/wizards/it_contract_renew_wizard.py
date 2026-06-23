from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _


class ItContractRenewWizard(models.TransientModel):
    _name = 'it.contract.renew.wizard'
    _description = "Assistant de renouvellement de contrat"

    contract_id = fields.Many2one(
        'it.contract', string="Contrat", required=True)
    current_date_end = fields.Date(
        related='contract_id.date_end', string="Fin actuelle")
    duration_months = fields.Integer(
        string="Durée du renouvellement (mois)", default=12, required=True)
    new_date_end = fields.Date(
        string="Nouvelle fin de validité", compute='_compute_new_date_end',
        store=True, readonly=False)
    new_amount = fields.Monetary(
        string="Nouveau montant", currency_field='currency_id')
    currency_id = fields.Many2one(related='contract_id.currency_id')

    @api.depends('contract_id', 'duration_months')
    def _compute_new_date_end(self):
        for wiz in self:
            base = wiz.contract_id.date_end or fields.Date.context_today(self)
            wiz.new_date_end = base + relativedelta(
                months=wiz.duration_months or 0)

    @api.onchange('contract_id')
    def _onchange_contract(self):
        if self.contract_id:
            self.new_amount = self.contract_id.amount

    def action_confirm(self):
        self.ensure_one()
        contract = self.contract_id
        old_end = contract.date_end
        contract.write({
            'date_start': old_end or contract.date_start,
            'date_end': self.new_date_end,
            'amount': self.new_amount or contract.amount,
            'renewed': True,
        })
        # Clôture les alertes liées au contrat.
        self.env['it.alerte'].search([
            ('contract_id', '=', contract.id),
            ('state', '=', 'new'),
        ]).action_mark_done()
        contract.message_post(body=_(
            "Contrat renouvelé jusqu'au %(date)s pour un montant de "
            "%(amount)s.",
            date=self.new_date_end,
            amount=self.new_amount or contract.amount))
        return {'type': 'ir.actions.act_window_close'}
