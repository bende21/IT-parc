/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

/**
 * Tableau de bord du parc informatique.
 * Composant OWL pur : aucune bibliothèque tierce.
 * Les données sont chargées via l'ORM (RPC) depuis le modèle Python
 * `it.dashboard` (méthode get_dashboard_data).
 */
export class ItParcDashboard extends Component {
    static template = "it_parc.Dashboard";
    static props = {
        action: { type: Object, optional: true },
        actionId: { optional: true },
        "*": true,
    };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            loading: true,
            data: null,
        });
        onWillStart(this.loadData.bind(this));
    }

    async loadData() {
        this.state.loading = true;
        this.state.data = await this.orm.call(
            "it.dashboard",
            "get_dashboard_data",
            []
        );
        this.state.loading = false;
    }

    async refresh() {
        await this.loadData();
    }

    formatNumber(value) {
        return new Intl.NumberFormat("fr-FR").format(value || 0);
    }

    /** Convertit la répartition par état en barres SVG normalisées. */
    get chartBars() {
        const data = this.state.data;
        if (!data) {
            return [];
        }
        const series = data.by_state || [];
        const max = Math.max(1, ...series.map((s) => s.value));
        const colors = {
            draft: "#6c757d",
            assigned: "#198754",
            maintenance: "#fd7e14",
            retired: "#dc3545",
        };
        return series.map((s) => ({
            label: s.label,
            value: s.value,
            height: Math.round((s.value / max) * 160),
            color: colors[s.key] || "#0d6efd",
        }));
    }

    /** Ouvre la liste des équipements filtrée sur un état. */
    openEquipments(domain) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Équipements",
            res_model: "it.equipment",
            views: [
                [false, "list"],
                [false, "form"],
            ],
            domain: domain || [],
        });
    }
}

registry.category("actions").add("it_parc.dashboard", ItParcDashboard);
