import base64
import io
from datetime import timedelta

from odoo import fields, models, _

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None


class ItExcelReport(models.AbstractModel):
    _name = 'it.excel.report'
    _description = "Générateur d'exports Excel du parc informatique"

    # ------------------------------------------------------------------
    #  Helpers
    # ------------------------------------------------------------------
    def _check_xlsxwriter(self):
        if xlsxwriter is None:
            from odoo.exceptions import UserError
            raise UserError(_(
                "La bibliothèque Python « xlsxwriter » est requise.\n"
                "Installez-la avec : pip install xlsxwriter"))

    def _deliver(self, output, filename):
        """Crée une pièce jointe et renvoie une action de téléchargement."""
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.getvalue()),
            'mimetype': 'application/vnd.openxmlformats-officedocument.'
                        'spreadsheetml.sheet',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }

    # ------------------------------------------------------------------
    #  1. Inventaire complet
    # ------------------------------------------------------------------
    def action_export_inventory(self):
        self._check_xlsxwriter()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet(_("Inventaire"))

        title_fmt = workbook.add_format({
            'bold': True, 'font_size': 14, 'font_color': '#1F4E78'})
        header_fmt = workbook.add_format({
            'bold': True, 'bg_color': '#1F4E78', 'font_color': 'white',
            'border': 1, 'align': 'center', 'valign': 'vcenter'})
        cell_fmt = workbook.add_format({'border': 1})
        money_fmt = workbook.add_format({'border': 1, 'num_format': '#,##0'})
        date_fmt = workbook.add_format(
            {'border': 1, 'num_format': 'dd/mm/yyyy'})

        sheet.merge_range(0, 0, 0, 9,
                          _("Inventaire du parc informatique - TECHPARK CI"),
                          title_fmt)
        headers = [
            _("Référence"), _("Désignation"), _("Catégorie"),
            _("N° de série"), _("État"), _("Employé"), _("Département"),
            _("Localisation"), _("Valeur d'achat"), _("Fin de garantie"),
        ]
        for col, head in enumerate(headers):
            sheet.write(2, col, head, header_fmt)
        widths = [14, 26, 18, 18, 14, 22, 20, 16, 14, 14]
        for col, width in enumerate(widths):
            sheet.set_column(col, col, width)

        state_labels = dict(
            self.env['it.equipment']._fields['state'].selection)
        site_labels = dict(
            self.env['it.equipment']._fields['site'].selection)
        row = 3
        equipments = self.env['it.equipment'].search([], order='code')
        for eq in equipments:
            sheet.write(row, 0, eq.code or '', cell_fmt)
            sheet.write(row, 1, eq.name or '', cell_fmt)
            sheet.write(row, 2, eq.category_id.name or '', cell_fmt)
            sheet.write(row, 3, eq.serial_number or '', cell_fmt)
            sheet.write(row, 4, state_labels.get(eq.state, ''), cell_fmt)
            sheet.write(row, 5, eq.employee_id.name or '', cell_fmt)
            sheet.write(row, 6, eq.department_id.name or '', cell_fmt)
            sheet.write(row, 7, site_labels.get(eq.site, ''), cell_fmt)
            sheet.write_number(row, 8, eq.purchase_value or 0.0, money_fmt)
            if eq.warranty_end_date:
                sheet.write_datetime(row, 9, eq.warranty_end_date, date_fmt)
            else:
                sheet.write(row, 9, '', cell_fmt)
            row += 1

        sheet.freeze_panes(3, 0)
        workbook.close()
        output.seek(0)
        return self._deliver(output, _("inventaire_parc_informatique.xlsx"))

    # ------------------------------------------------------------------
    #  2. Synthèse des coûts de maintenance par asset et par mois
    # ------------------------------------------------------------------
    def action_export_maintenance_costs(self):
        self._check_xlsxwriter()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet(_("Coûts maintenance"))

        title_fmt = workbook.add_format({
            'bold': True, 'font_size': 14, 'font_color': '#1F4E78'})
        header_fmt = workbook.add_format({
            'bold': True, 'bg_color': '#1F4E78', 'font_color': 'white',
            'border': 1, 'align': 'center'})
        cell_fmt = workbook.add_format({'border': 1})
        money_fmt = workbook.add_format({'border': 1, 'num_format': '#,##0'})
        total_fmt = workbook.add_format({
            'border': 1, 'num_format': '#,##0', 'bold': True,
            'bg_color': '#D9E1F2'})

        interventions = self.env['it.intervention'].search(
            [('date_start', '!=', False)])

        # Construit l'ensemble des mois et des équipements.
        months = sorted({
            i.date_start.strftime('%Y-%m') for i in interventions})
        equipments = interventions.mapped('equipment_id').sorted('code')

        # matrice[equipment][month] = coût
        matrix = {}
        for i in interventions:
            key = i.date_start.strftime('%Y-%m')
            matrix.setdefault(i.equipment_id.id, {}).setdefault(key, 0.0)
            matrix[i.equipment_id.id][key] += i.cost or 0.0

        sheet.merge_range(0, 0, 0, len(months) + 1,
                          _("Synthèse des coûts de maintenance par asset "
                            "et par mois"), title_fmt)
        sheet.write(2, 0, _("Équipement"), header_fmt)
        for col, month in enumerate(months, start=1):
            sheet.write(2, col, month, header_fmt)
        sheet.write(2, len(months) + 1, _("Total"), header_fmt)
        sheet.set_column(0, 0, 28)
        sheet.set_column(1, len(months) + 1, 12)

        row = 3
        col_totals = [0.0] * len(months)
        for eq in equipments:
            sheet.write(row, 0, eq.name or eq.code or '', cell_fmt)
            line_total = 0.0
            for col, month in enumerate(months):
                value = matrix.get(eq.id, {}).get(month, 0.0)
                sheet.write_number(row, col + 1, value, money_fmt)
                line_total += value
                col_totals[col] += value
            sheet.write_number(row, len(months) + 1, line_total, total_fmt)
            row += 1

        # Ligne des totaux par mois.
        sheet.write(row, 0, _("Total"), total_fmt)
        for col, value in enumerate(col_totals):
            sheet.write_number(row, col + 1, value, total_fmt)
        sheet.write_number(row, len(months) + 1, sum(col_totals), total_fmt)

        sheet.freeze_panes(3, 1)
        workbook.close()
        output.seek(0)
        return self._deliver(output, _("couts_maintenance.xlsx"))

    # ------------------------------------------------------------------
    #  3. Contrats expirant dans les 60 jours (mise en couleur)
    # ------------------------------------------------------------------
    def action_export_expiring_contracts(self):
        self._check_xlsxwriter()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet(_("Contrats à échéance"))

        title_fmt = workbook.add_format({
            'bold': True, 'font_size': 14, 'font_color': '#1F4E78'})
        header_fmt = workbook.add_format({
            'bold': True, 'bg_color': '#1F4E78', 'font_color': 'white',
            'border': 1, 'align': 'center'})
        cell_fmt = workbook.add_format({'border': 1})
        money_fmt = workbook.add_format({'border': 1, 'num_format': '#,##0'})
        date_fmt = workbook.add_format(
            {'border': 1, 'num_format': 'dd/mm/yyyy'})
        red_fmt = workbook.add_format({
            'border': 1, 'bg_color': '#F8696B', 'font_color': 'white'})
        orange_fmt = workbook.add_format({
            'border': 1, 'bg_color': '#FFEB84'})

        today = fields.Date.context_today(self)
        limit = today + timedelta(days=60)
        contracts = self.env['it.contract'].search([
            ('date_end', '<=', limit),
        ], order='date_end')

        sheet.merge_range(0, 0, 0, 5,
                          _("Contrats expirant dans les 60 jours"), title_fmt)
        headers = [_("Contrat"), _("Fournisseur"), _("Type"),
                   _("Fin de validité"), _("Jours restants"), _("Montant")]
        for col, head in enumerate(headers):
            sheet.write(2, col, head, header_fmt)
        sheet.set_column(0, 0, 26)
        sheet.set_column(1, 1, 24)
        sheet.set_column(2, 5, 16)

        type_labels = dict(
            self.env['it.contract']._fields['contract_type'].selection)
        row = 3
        for c in contracts:
            days = c.days_left
            # Rouge si expiré ou < 15 jours, orange sinon.
            row_fmt = cell_fmt
            if days < 0 or days <= 15:
                row_fmt = red_fmt
            elif days <= 60:
                row_fmt = orange_fmt
            sheet.write(row, 0, c.name or '', row_fmt)
            sheet.write(row, 1, c.partner_id.name or '', row_fmt)
            sheet.write(row, 2, type_labels.get(c.contract_type, ''), row_fmt)
            if c.date_end:
                sheet.write_datetime(row, 3, c.date_end, date_fmt)
            else:
                sheet.write(row, 3, '', row_fmt)
            sheet.write_number(row, 4, days, row_fmt)
            sheet.write_number(row, 5, c.amount or 0.0, money_fmt)
            row += 1

        sheet.freeze_panes(3, 0)
        workbook.close()
        output.seek(0)
        return self._deliver(output, _("contrats_expirants_60j.xlsx"))
