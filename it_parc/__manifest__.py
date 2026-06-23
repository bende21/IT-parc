{
    'name': 'Gestion de parc informatique (it_parc)',
    'version': '18.0.1.0.0',
    'category': 'Inventory/IT',
    'summary': "Gestion centralisée du parc informatique : équipements, "
               "affectations, interventions, contrats, alertes et reporting.",
    'description': """
Gestion de parc informatique (it_parc)
======================================

Module de gestion du parc informatique interne de TECHPARK CI.

Il couvre le référentiel des équipements (workflow Brouillon, Affecté,
En maintenance, Retiré), l'affectation aux employés et départements avec
historique complet, le suivi des interventions de maintenance, les contrats
fournisseurs, les alertes automatiques de garantie et de contrat, l'import
CSV en masse, les rapports PDF QWeb, les exports Excel et un tableau de bord
OWL personnalisé.
""",
    'author': 'TECHPARK CI',
    'website': 'https://www.techpark.ci',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'hr',
        'contacts',
        'stock',
        'purchase',
        'account',
        'maintenance',
        'web',
    ],
    'external_dependencies': {
        'python': ['xlsxwriter'],
    },
    'data': [
        'security/it_parc_security.xml',
        'security/ir.model.access.csv',
        'data/it_parc_data.xml',
        'wizards/it_reassign_wizard_views.xml',
        'wizards/it_contract_renew_wizard_views.xml',
        'wizards/it_alert_scan_wizard_views.xml',
        'wizards/it_import_wizard_views.xml',
        'wizards/it_maintenance_report_wizard_views.xml',
        'report/report_actions.xml',
        'report/it_equipment_report.xml',
        'report/it_inventory_report.xml',
        'report/it_maintenance_report.xml',
        'views/it_equipment_views.xml',
        'views/it_assignment_views.xml',
        'views/it_intervention_views.xml',
        'views/it_contract_views.xml',
        'views/it_alerte_views.xml',
        'views/it_dashboard_views.xml',
        'views/it_parc_menus.xml',
    ],
    'demo': [
        'data/it_parc_demo.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'it_parc/static/src/dashboard/dashboard.scss',
            'it_parc/static/src/dashboard/dashboard.xml',
            'it_parc/static/src/dashboard/dashboard.js',
        ],
    },
    'installable': True,
    'application': True,
}
