//$(document).on('app_ready', function() {
frappe.router.on('change', () => {
if (frappe.get_route_str() === 'desk' || frappe.get_route_str() === '') {
// 1. Liste des DocTypes et états à vérifier par périmètre
    const doctypes_to_check = [
        { doctype: "Sales Invoice", label: "Factures Vente Impayées", filters: { status: ["in", ["Unpaid", "Overdue"]] } },
        { doctype: "Sales Order", label: "Commandes Vente Brouillon", filters: { docstatus: 0 } },
        { doctype: "Delivery Note", label: "Bon de Livraison Brouillon", filters: { docstatus: 0 } },
        { doctype: "Purchase Order", label: "Commandes Achat Brouillon", filters: { docstatus: 0 } },
        { doctype: "Purchase Invoice", label: "Factures Achat Impayées", filters: { status: ["in", ["Unpaid", "Overdue"]] } },
        { doctype: "Material Request", label: "Demandes de Matériel en Attente", filters: { status: "Pending" } },
        { doctype: "Material Request", label: "Demandes de Matériel Brouillon", filters: { status: "Draft" } },
        { doctype: "Stock Entry", label: "Mouvements de Stock Brouillon", filters: { docstatus: 0 } },
        { doctype: "Work Order", label: "Ordres de Fabrication en Cours", filters: { status: ["in", ["Not Started", "In Process"]] } }
    ];

    let pending_summary = [];
    let promises = [];

    // 2. Vérifier les autorisations et récupérer le nombre de documents
    doctypes_to_check.forEach(item => {
        if (frappe.model.can_read(item.doctype)) {
            let p = frappe.db.count(item.doctype, { filters: item.filters }).then(count => {
                if (count > 0) {
                    pending_summary.push({
                        label: item.label,
                        doctype: item.doctype,
                        count: count,
                        filters: item.filters
                    });
                }
            });
            promises.push(p);
        }
    });

    // 3. Afficher la modale quand toutes les requêtes sont terminées
    Promise.all(promises).then(() => {
        if (pending_summary.length > 0) {
            let html_content = `<p>Bonjour <b>${frappe.session.user_fullname}</b>,</p>`;
            html_content += `<p>Attention, Documents en attente:</p><br>`;
            html_content += `<table class="table table-hover">`;

            pending_summary.forEach(row => {
                let route = `frappe.set_route("List", "${row.doctype}", ${JSON.stringify(row.filters)})`;
                html_content += `<tr>
                    <td><b><a href="#" onclick='${route}; cur_dialog.hide();' >${row.label}</a></b></td>
                    <td style="text-align: center;"><span class="badge badge-danger">${row.count}</span></td>
                </tr>`;
            });

            html_content += `</tbody></table>`;

            // Création de la boîte de dialogue
            let d = new frappe.ui.Dialog({
                title: __('⚠️  Documents en attente de traitement'),
                fields: [{
                    fieldtype: 'HTML',
                    fieldname: 'summary_html',
                    options: html_content
                }],
                primary_action_label: __('Fermer'),
                primary_action(values) {
                    d.hide();
                }
            });

            d.show();
        }
    });

    }
});
