# it_parc — Gestion de parc informatique (module Odoo 18)

Module Odoo 18 personnalisé développé pour **TECHPARK CI** : gestion centralisée
du parc informatique interne (équipements, affectations, interventions, contrats
fournisseurs, alertes, reporting PDF/Excel et tableau de bord OWL).

> Le module installable se trouve dans le dossier [`it_parc/`](./it_parc).

---

## 📦 Contenu du dépôt

```
.
├── README.md          ← ce fichier (instructions d'installation)
├── .gitignore
└── it_parc/           ← le module Odoo 18 (à copier dans vos addons)
    ├── __manifest__.py
    ├── models/        # équipements, affectations, interventions, contrats, alertes
    ├── views/         # vues, menus, dashboard
    ├── wizards/       # réaffectation, renouvellement, scan alertes, import CSV, rapport période
    ├── report/        # dashboard (RPC), exports Excel (xlsxwriter), rapports QWeb
    ├── security/      # groupes, droits d'accès (CSV), règles (ir.rule)
    ├── data/          # séquences, crons, paramètres, données de démo (it_parc_demo.xml)
    ├── controllers/
    ├── static/src/dashboard/   # composant OWL (js / xml / scss)
    └── README.md      # documentation détaillée du module
```

---

## ✅ Fonctionnalités

1. **Gestion des équipements** — workflow Brouillon → Affecté → En maintenance → Retiré, n° de série, valeur, garantie.
2. **Affectation aux employés** — lien employé/département, historique complet, wizard de réaffectation.
3. **Suivi des interventions** — corrective/préventive, durée calculée, coût, vue calendrier, vues pivot & graphique.
4. **Contrats fournisseurs** — jours restants, wizard de renouvellement.
5. **Alertes automatiques** — `it.alerte` + tâche planifiée (`ir.cron`) + wizard de scan + activités de relance.
6. **Import CSV** — import en masse avec détection des doublons et rapport.
7. **Rapports PDF (QWeb)** — fiche équipement, inventaire, historique des maintenances par période.
8. **Exports Excel (xlsxwriter)** — inventaire, coûts de maintenance par asset/mois, contrats expirant (couleur conditionnelle).
9. **Dashboard OWL** — 4+ KPIs + graphique SVG, données via RPC.

---

## 🛠️ Prérequis

- **Odoo 18** (Community ou Enterprise)
- **Python 3.10 – 3.12**
- **PostgreSQL**
- Bibliothèque Python **`xlsxwriter`** :

```bash
pip install xlsxwriter
```

---

## 🚀 Installation pas à pas

### 1. Récupérer le module

```bash
git clone https://github.com/<votre-utilisateur>/<votre-repo>.git
```

### 2. Placer le module dans le chemin des addons

Copiez le dossier **`it_parc/`** dans votre répertoire d'addons Odoo
(ou ajoutez le chemin du dépôt à `--addons-path`).

```bash
cp -r <repo>/it_parc /chemin/vers/odoo/addons/
```

### 3. Mettre à jour la liste des applications

Démarrez Odoo, activez le **mode développeur**, puis
*Applications → Mettre à jour la liste des applications*.

### 4. Installer le module

Via l'interface : cherchez **« Gestion de parc informatique »** et cliquez sur *Installer*.

**Ou** en ligne de commande (recommandé, charge aussi les données de démo) :

```bash
./odoo-bin -d <votre_base> -i it_parc \
  --addons-path=addons,odoo/addons,/chemin/vers/repo
```

Le module s'installe **sans erreur ni warning** et sans modifier le code natif
d'Odoo (héritage Python/XML uniquement).

### 5. Accéder à l'application

Ouvrez `http://localhost:8069/odoo`, connectez-vous, puis cliquez sur le menu
**« Parc Informatique »** → **Tableau de bord**.

---

## 👥 Groupes de sécurité

- **IT Technicien** — lecture du parc + création/suivi des interventions.
- **IT Manager** — accès complet (équipements, affectations, contrats, alertes, imports, configuration).

Affectez ces groupes à vos utilisateurs via *Paramètres → Utilisateurs*.

---

## 🧪 Données de démonstration

Le fichier `it_parc/data/it_parc_demo.xml` fournit **10 équipements, 3 contrats
et 5 interventions** (+ catégories, départements, employés, fournisseurs) pour
une démonstration immédiate, sans saisie manuelle. Les données de démo sont
chargées automatiquement à l'installation en ligne de commande (`-i it_parc`).

---

## 📥 Format du fichier d'import CSV

Colonnes reconnues (`name` obligatoire ; séparateur `,` `;` ou tabulation ; UTF-8) :

```
name;serial_number;category;brand;model_name;purchase_value;warranty_end_date
Latitude 5540;SN-001;Ordinateur portable;Dell;Latitude 5540;850000;2027-01-15
```

Les doublons (n° de série déjà présent) sont ignorés et listés dans le rapport d'import.

---

## ⚙️ Configuration

Le seuil d'anticipation des alertes (en jours) est stocké dans le paramètre
système `it_parc.alert_delay_days` (défaut : **30**), ajustable depuis
*Configuration → Scanner les alertes*.
