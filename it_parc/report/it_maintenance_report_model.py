from odoo import api, fields, models


class ReportItMaintenance(models.AbstractModel):
    _name = 'report.it_parc.report_it_maintenance'
    _description = "Valeurs du rapport historique des maintenances"

    @api.model
    def _get_report_values(self, docids, data=None):
        """Construit les lignes d'interventions, filtrées par période et
        par département/catégorie si fournis (via le wizard)."""
        equipments = self.env['it.equipment'].browse(docids)
        date_from = data and data.get('date_from')
        date_to = data and data.get('date_to')
        if date_from:
            date_from = fields.Date.to_date(date_from)
        if date_to:
            date_to = fields.Date.to_date(date_to)

        lines_map = {}
        total_map = {}
        grand_total = 0.0
        for equipment in equipments:
            lines = equipment.intervention_ids
            if date_from:
                lines = lines.filtered(
                    lambda l: l.date_start
                    and l.date_start.date() >= date_from)
            if date_to:
                lines = lines.filtered(
                    lambda l: l.date_start
                    and l.date_start.date() <= date_to)
            lines = lines.sorted('date_start')
            lines_map[equipment.id] = lines
            line_total = sum(lines.mapped('cost'))
            total_map[equipment.id] = line_total
            grand_total += line_total

        return {
            'doc_ids': docids,
            'doc_model': 'it.equipment',
            'docs': equipments,
            'data': data or {},
            'date_from': date_from,
            'date_to': date_to,
            'lines_map': lines_map,
            'total_map': total_map,
            'grand_total': grand_total,
        }
