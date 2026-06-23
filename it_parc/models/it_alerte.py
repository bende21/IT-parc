from odoo import api, fields, models, _


class ItAlerte(models.Model):
    _name = 'it.alerte'
    _description = "Alerte de parc informatique"
    _order = 'date_due, id desc'

    name = fields.Char(string="Libellé", required=True)
    alert_type = fields.Selection([
        ('warranty', "Fin de garantie"),
        ('contract', "Expiration de contrat"),
    ], string="Type", required=True)
    equipment_id = fields.Many2one(
        'it.equipment', string="Équipement", ondelete='cascade')
    contract_id = fields.Many2one(
        'it.contract', string="Contrat", ondelete='cascade')
    date_due = fields.Date(string="Échéance")
    days_left = fields.Integer(string="Jours restants")
    state = fields.Selection([
        ('new', "Nouvelle"),
        ('done', "Traitée"),
    ], string="État", default='new', required=True)
    note = fields.Text(string="Note")

    def action_mark_done(self):
        self.write({'state': 'done'})

    def action_reset(self):
        self.write({'state': 'new'})

    @api.model
    def _cron_generate_alerts(self):
        """Tâche planifiée : génère les alertes garanties + contrats."""
        return self.generate_alerts()

    @api.model
    def _get_it_managers(self):
        """Utilisateurs du groupe IT Manager (fallback : admin)."""
        managers = self.env.ref('it_parc.group_it_manager').users.filtered(
            lambda u: u.active)
        return managers or self.env.ref('base.user_admin')

    def _schedule_activity(self, record, summary, deadline):
        """Planifie une relance (activité To-Do) sur le document concerné."""
        manager = self._get_it_managers()[:1]
        if not record or not manager:
            return
        record.activity_schedule(
            'mail.mail_activity_data_todo',
            date_deadline=deadline,
            summary=summary,
            user_id=manager.id)

    @api.model
    def generate_alerts(self):
        """Crée les alertes pour les garanties et contrats arrivant à
        échéance dans le délai paramétré. Retourne le nombre créé."""
        Equipment = self.env['it.equipment']
        threshold = Equipment._get_alert_delay()
        today = fields.Date.context_today(self)
        created = 0

        # --- Garanties ---
        equipments = Equipment.search([
            ('warranty_end_date', '!=', False),
            ('state', '!=', 'retired'),
            ('warranty_end_date', '>=', today),
        ])
        for equipment in equipments:
            days = (equipment.warranty_end_date - today).days
            if days > threshold:
                continue
            exists = self.search_count([
                ('alert_type', '=', 'warranty'),
                ('equipment_id', '=', equipment.id),
                ('state', '=', 'new'),
            ])
            if exists:
                continue
            self.create({
                'name': _("Garantie de %s expire dans %s jours",
                          equipment.name, days),
                'alert_type': 'warranty',
                'equipment_id': equipment.id,
                'date_due': equipment.warranty_end_date,
                'days_left': days,
            })
            self._schedule_activity(
                equipment,
                _("Garantie à renouveler : %s", equipment.name),
                equipment.warranty_end_date)
            created += 1

        # --- Contrats ---
        contracts = self.env['it.contract'].search([
            ('date_end', '!=', False),
            ('date_end', '>=', today),
        ])
        for contract in contracts:
            days = (contract.date_end - today).days
            if days > threshold:
                continue
            exists = self.search_count([
                ('alert_type', '=', 'contract'),
                ('contract_id', '=', contract.id),
                ('state', '=', 'new'),
            ])
            if exists:
                continue
            self.create({
                'name': _("Contrat %s expire dans %s jours",
                          contract.name, days),
                'alert_type': 'contract',
                'contract_id': contract.id,
                'date_due': contract.date_end,
                'days_left': days,
            })
            self._schedule_activity(
                contract,
                _("Contrat à renouveler : %s", contract.name),
                contract.date_end)
            created += 1

        return created

    # ------------------------------------------------------------------
    #  Digest e-mail hebdomadaire
    # ------------------------------------------------------------------
    @api.model
    def _cron_email_digest(self):
        """Envoie un récapitulatif hebdomadaire des échéances aux managers."""
        Equipment = self.env['it.equipment']
        warranties = Equipment.search([
            ('warranty_state', 'in', ('expiring', 'expired')),
            ('state', '!=', 'retired'),
        ], order='warranty_end_date')
        contracts = self.env['it.contract'].search([
            ('state', 'in', ('expiring', 'expired')),
        ], order='date_end')
        if not warranties and not contracts:
            return False

        emails = [u.email for u in self._get_it_managers() if u.email]
        if not emails:
            return False

        body = self._build_digest_html(warranties, contracts)
        mail = self.env['mail.mail'].sudo().create({
            'subject': _("Parc informatique — échéances à surveiller"),
            'body_html': body,
            'email_to': ','.join(emails),
            'auto_delete': True,
        })
        mail.send()
        return True

    def _build_digest_html(self, warranties, contracts):
        today = fields.Date.context_today(self)
        html = ['<div style="font-family:Arial,sans-serif;">']
        html.append('<h2 style="color:#1F4E78;">Échéances du parc informatique</h2>')
        html.append('<p>Récapitulatif au %s.</p>' % today.strftime('%d/%m/%Y'))

        if warranties:
            html.append('<h3>Garanties (%s)</h3>' % len(warranties))
            html.append('<table border="1" cellpadding="6" '
                        'style="border-collapse:collapse;">')
            html.append('<tr style="background:#1F4E78;color:#fff;">'
                        '<th>Équipement</th><th>Employé</th>'
                        '<th>Fin de garantie</th><th>Jours restants</th></tr>')
            for eq in warranties:
                color = '#F8696B' if eq.warranty_days_left < 0 else '#FFEB84'
                html.append(
                    '<tr style="background:%s;"><td>%s</td><td>%s</td>'
                    '<td>%s</td><td>%s</td></tr>' % (
                        color, eq.name, eq.employee_id.name or '—',
                        eq.warranty_end_date or '', eq.warranty_days_left))
            html.append('</table>')

        if contracts:
            html.append('<h3>Contrats (%s)</h3>' % len(contracts))
            html.append('<table border="1" cellpadding="6" '
                        'style="border-collapse:collapse;">')
            html.append('<tr style="background:#1F4E78;color:#fff;">'
                        '<th>Contrat</th><th>Fournisseur</th>'
                        '<th>Fin de validité</th><th>Jours restants</th></tr>')
            for c in contracts:
                color = '#F8696B' if c.days_left < 0 else '#FFEB84'
                html.append(
                    '<tr style="background:%s;"><td>%s</td><td>%s</td>'
                    '<td>%s</td><td>%s</td></tr>' % (
                        color, c.name, c.partner_id.name or '—',
                        c.date_end or '', c.days_left))
            html.append('</table>')

        html.append('</div>')
        return ''.join(html)
