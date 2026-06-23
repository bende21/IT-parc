from odoo import api, fields, models


class ItDashboard(models.AbstractModel):
    _name = 'it.dashboard'
    _description = "Données du tableau de bord du parc informatique"

    @api.model
    def get_dashboard_data(self):
        """Renvoie les indicateurs et données graphiques pour le
        composant OWL. Appelé via RPC (useService('orm'))."""
        Equipment = self.env['it.equipment']
        Contract = self.env['it.contract']
        today = fields.Date.context_today(self)

        total = Equipment.search_count([])
        assigned = Equipment.search_count([('state', '=', 'assigned')])
        in_maintenance = Equipment.search_count([('state', '=', 'maintenance')])
        retired = Equipment.search_count([('state', '=', 'retired')])
        draft = Equipment.search_count([('state', '=', 'draft')])

        active_total = total - retired
        # Taux d'immobilisation = part du parc actif en maintenance.
        immo_rate = round(
            (in_maintenance / active_total) * 100, 1) if active_total else 0.0

        # Coût total de possession (valeur d'achat + maintenance).
        equipments = Equipment.search([])
        purchase_value = sum(equipments.mapped('purchase_value'))
        maintenance_cost = sum(equipments.mapped('maintenance_cost_total'))
        tco = purchase_value + maintenance_cost

        # Contrats / garanties expirant prochainement.
        threshold = Equipment._get_alert_delay()
        contracts_expiring = Contract.search_count([
            ('state', 'in', ('expiring', 'expired')),
        ])
        warranty_expiring = Equipment.search_count([
            ('warranty_state', 'in', ('expiring', 'expired')),
            ('state', '!=', 'retired'),
        ])

        # Répartition par état (graphique).
        state_labels = dict(Equipment._fields['state'].selection)
        by_state = []
        for key, label in Equipment._fields['state'].selection:
            count = {
                'draft': draft, 'assigned': assigned,
                'maintenance': in_maintenance, 'retired': retired,
            }[key]
            by_state.append({'key': key, 'label': label, 'value': count})

        # Répartition par catégorie (graphique alternatif).
        cat_data = Equipment._read_group(
            [], groupby=['category_id'], aggregates=['__count'])
        by_category = [{
            'label': cat.name if cat else "Sans catégorie",
            'value': count,
        } for cat, count in cat_data]

        # Coût de maintenance par mois (6 derniers mois).
        cost_by_month = self.env['it.intervention']._read_group(
            [('date_start', '!=', False)],
            groupby=['date_start:month'], aggregates=['cost:sum'])
        monthly = [{
            'label': fields.Date.to_string(period)[:7] if period else '',
            'value': round(amount or 0.0, 2),
        } for period, amount in cost_by_month][-6:]

        return {
            'currency': self.env.company.currency_id.symbol or 'FCFA',
            'kpis': {
                'total': total,
                'assigned': assigned,
                'in_maintenance': in_maintenance,
                'immobilization_rate': immo_rate,
                'tco': tco,
                'contracts_expiring': contracts_expiring,
                'warranty_expiring': warranty_expiring,
                'alert_delay': threshold,
            },
            'by_state': by_state,
            'by_category': by_category,
            'cost_by_month': monthly,
        }
