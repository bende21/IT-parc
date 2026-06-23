import base64
import csv
import io

from odoo import fields, models, _
from odoo.exceptions import UserError


class ItImportWizard(models.TransientModel):
    _name = 'it.import.wizard'
    _description = "Assistant d'import CSV des équipements"

    csv_file = fields.Binary(string="Fichier CSV", required=True)
    filename = fields.Char(string="Nom du fichier")
    delimiter = fields.Selection([
        (',', "Virgule (,)"),
        (';', "Point-virgule (;)"),
        ('\t', "Tabulation"),
    ], string="Séparateur", default=';', required=True)

    state = fields.Selection([
        ('draft', "Configuration"),
        ('done', "Rapport"),
    ], default='draft')
    report = fields.Html(string="Rapport d'import", readonly=True)
    created_count = fields.Integer(readonly=True)
    skipped_count = fields.Integer(readonly=True)
    error_count = fields.Integer(readonly=True)

    def action_import(self):
        self.ensure_one()
        if not self.csv_file:
            raise UserError(_("Veuillez sélectionner un fichier CSV."))

        try:
            content = base64.b64decode(self.csv_file)
            text = content.decode('utf-8-sig')
        except Exception:
            raise UserError(_(
                "Impossible de lire le fichier. Vérifiez qu'il est encodé "
                "en UTF-8."))

        reader = csv.DictReader(
            io.StringIO(text), delimiter=self.delimiter)
        if not reader.fieldnames:
            raise UserError(_("Le fichier CSV est vide ou mal formaté."))

        Equipment = self.env['it.equipment']
        Category = self.env['it.equipment.category']
        created, skipped, errors = [], [], []

        # Colonnes attendues (insensibles à la casse / espaces).
        def norm(key):
            return (key or '').strip().lower()

        field_map = {norm(f): f for f in reader.fieldnames}
        required = 'name'
        if required not in field_map:
            raise UserError(_(
                "Le fichier doit contenir au minimum une colonne « name ».\n"
                "Colonnes détectées : %s",
                ", ".join(reader.fieldnames)))

        for index, raw in enumerate(reader, start=2):
            row = {norm(k): (v or '').strip() for k, v in raw.items()}
            name = row.get('name')
            serial = row.get('serial_number')
            if not name:
                errors.append((index, _("Désignation manquante")))
                continue

            # Détection des doublons par numéro de série.
            if serial:
                existing = Equipment.search_count(
                    [('serial_number', '=', serial)])
                if existing:
                    skipped.append(
                        (index, name, _("Doublon (n° de série %s)", serial)))
                    continue

            vals = {
                'name': name,
                'serial_number': serial or False,
                'brand': row.get('brand') or False,
                'model_name': row.get('model_name') or False,
            }
            # Catégorie : recherche ou création.
            cat_name = row.get('category')
            if cat_name:
                category = Category.search(
                    [('name', '=ilike', cat_name)], limit=1)
                if not category:
                    category = Category.create({'name': cat_name})
                vals['category_id'] = category.id
            # Valeur d'achat.
            if row.get('purchase_value'):
                try:
                    vals['purchase_value'] = float(
                        row['purchase_value'].replace(' ', '').replace(',', '.'))
                except ValueError:
                    errors.append(
                        (index, _("Valeur d'achat invalide : %s",
                                  row['purchase_value'])))
                    continue
            # Date de garantie.
            if row.get('warranty_end_date'):
                try:
                    vals['warranty_end_date'] = fields.Date.to_date(
                        row['warranty_end_date'])
                except Exception:
                    errors.append(
                        (index, _("Date de garantie invalide : %s",
                                  row['warranty_end_date'])))
                    continue

            try:
                equipment = Equipment.create(vals)
                created.append((index, equipment.display_name))
            except Exception as exc:  # noqa: BLE001
                errors.append((index, str(exc)))

        self.created_count = len(created)
        self.skipped_count = len(skipped)
        self.error_count = len(errors)
        self.state = 'done'
        self.report = self._build_report(created, skipped, errors)

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'it.import.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def _build_report(self, created, skipped, errors):
        html = ['<div>']
        html.append(_(
            "<h4>Résumé : %(c)s créé(s), %(s)s ignoré(s), %(e)s en erreur</h4>",
            c=len(created), s=len(skipped), e=len(errors)))

        if created:
            html.append('<p style="color:#0a7d2c;"><b>%s</b></p><ul>'
                        % _("Lignes créées"))
            for line, label in created:
                html.append('<li>%s — %s</li>' % (
                    _("Ligne %s", line), label))
            html.append('</ul>')

        if skipped:
            html.append('<p style="color:#b58100;"><b>%s</b></p><ul>'
                        % _("Lignes ignorées (doublons)"))
            for line, name, reason in skipped:
                html.append('<li>%s — %s : %s</li>' % (
                    _("Ligne %s", line), name, reason))
            html.append('</ul>')

        if errors:
            html.append('<p style="color:#c0392b;"><b>%s</b></p><ul>'
                        % _("Lignes en erreur"))
            for line, reason in errors:
                html.append('<li>%s — %s</li>' % (
                    _("Ligne %s", line), reason))
            html.append('</ul>')

        html.append('</div>')
        return ''.join(html)
