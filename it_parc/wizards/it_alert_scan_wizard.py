from odoo import fields, models, _


class ItAlertScanWizard(models.TransientModel):
    _name = 'it.alert.scan.wizard'
    _description = "Assistant de scan des alertes"

    delay_days = fields.Integer(
        string="Délai d'anticipation (jours)", required=True,
        default=lambda self: self.env['it.equipment']._get_alert_delay(),
        help="Les garanties et contrats expirant dans ce délai génèrent "
             "une alerte.")
    result_message = fields.Char(string="Résultat", readonly=True)

    def action_scan(self):
        self.ensure_one()
        # Applique temporairement le délai choisi pour ce scan.
        self.env['ir.config_parameter'].sudo().set_param(
            'it_parc.alert_delay_days', str(self.delay_days))
        created = self.env['it.alerte'].generate_alerts()
        self.result_message = _("%s nouvelle(s) alerte(s) générée(s).",
                                created)
        return {
            'type': 'ir.actions.act_window',
            'name': _("Alertes"),
            'res_model': 'it.alerte',
            'view_mode': 'list,form',
            'domain': [('state', '=', 'new')],
            'target': 'current',
        }
