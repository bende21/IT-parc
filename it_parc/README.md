# it_parc — Gestion de parc informatique (Odoo 18)

Module Odoo 18 personnalisé développé pour **TECHPARK CI** afin de centraliser
la gestion du parc informatique interne : équipements, affectations,
interventions de maintenance, contrats fournisseurs, alertes, reporting et
tableau de bord.

## Fonctionnalités

| N° | Fonctionnalité | Détails |
|----|----------------|---------|
| 01 | Gestion des équipements | Workflow **Brouillon → Affecté → En maintenance → Retiré**, n° de série, valeur d'achat, garantie. |
| 02 | Affectation aux employés | Lien employé / département, **historique complet**, wizard de réaffectation avec motif. |
| 03 | Suivi des interventions | Maintenance corrective/préventive, durée calculée, coût, **vue calendrier**. |
| 04 | Contrats fournisseurs | Période de validité, montant, équipements couverts, jours restants, **wizard de renouvellement**. |
| 05 | Alertes automatiques | Modèle `it.alerte`, **tâche planifiée (`ir.cron`)** + wizard de scan manuel. |
| 06 | Import CSV | Wizard d'import en masse avec **détection des doublons** par n° de série et rapport. |
| 07 | Rapports PDF (QWeb) | Fiche équipement, inventaire complet, historique des maintenances. |
| 08 | Exports Excel | Inventaire complet, coûts de maintenance par asset/mois, contrats expirant 60j (mise en couleur). |
| 09 | Dashboard OWL | Composant **OWL** : 4+ KPIs, graphique SVG, données via **RPC**. |

## Prérequis

- **Odoo 18 Enterprise**
- **Python 3.11+**
- Bibliothèque Python `xlsxwriter` :

```bash
pip install xlsxwriter
```

## Installation

1. Copier le dossier `it_parc/` dans votre répertoire d'addons Odoo.
2. Mettre à jour la liste des applications.
3. Installer / mettre à jour le module :

```bash
odoo-bin -u it_parc -d <votre_base>
```

Le module s'installe sans modification du code natif d'Odoo (héritage
Python/XML uniquement).

## Sécurité

Deux groupes sont créés :

- **IT Technicien** — lecture du parc + création/suivi des interventions.
- **IT Manager** — accès complet (équipements, affectations, contrats,
  alertes, imports, configuration).

Les droits sont définis dans `security/ir.model.access.csv` et
`security/it_parc_security.xml` (`ir.rule`).

## Données de démonstration

Le fichier `data/it_parc_demo.xml` fournit **10 équipements, 3 contrats et
5 interventions**, ainsi que catégories, départements, employés et
fournisseurs, pour une démonstration immédiate.

## Format du fichier d'import CSV

Colonnes reconnues (la colonne `name` est obligatoire) :

```
name;serial_number;category;brand;model_name;purchase_value;warranty_end_date
Latitude 5540;SN-001;Ordinateur portable;Dell;Latitude 5540;850000;2027-01-15
```

- Séparateur configurable (`,` `;` ou tabulation).
- Encodage **UTF-8**.
- Les doublons (n° de série déjà présent) sont ignorés et listés dans le
  rapport d'import.

## Structure du module

```
it_parc/
├── models/        # Équipements, affectations, interventions, contrats, alertes
├── wizards/       # Réaffectation, renouvellement, scan alertes, import CSV
├── report/        # Données dashboard, exports Excel, modèles QWeb
├── security/      # Groupes, droits d'accès, règles
├── views/         # Vues, menus, dashboard
├── data/          # Séquences, cron, paramètres, démo
├── controllers/   # (téléchargement via route native)
└── static/src/dashboard/   # Composant OWL (js / xml / scss)
```

## Configuration

Le seuil d'anticipation des alertes (en jours) est stocké dans le paramètre
système `it_parc.alert_delay_days` (valeur par défaut : **30**). Il peut être
ajusté depuis le wizard *Configuration → Scanner les alertes*.
