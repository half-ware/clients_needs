//$(document).on('app_ready', function() {
frappe.router.on('change', () => {
if (frappe.get_route_str() === 'desk' || frappe.get_route_str() === '') {
        frappe.db.get_list('Notification Log', {
            fields: ['name', 'subject', 'creation', 'document_type', 'document_name'],
            filters: {
                'for_user': frappe.session.user,
                'read': 0
            },
            limit: 5,
            order_by: 'creation desc'
        }).then(notifications => {

            // 2. Récupérer la liste des notes publiques (max 5)
            frappe.db.get_list('Note', {
                fields: ['name', 'title','content'],
                filters: { 'public': 1, 'notify_on_login': 1, 'notify_on_every_login' : 1},
                limit: 5,
                order_by: 'modified desc'
            }).then(notes => {

                // Si aucune notification ni note n'est à afficher, on arrête là
                if (notifications.length === 0 && notes.length === 0) return;

                let html_content = '<div style="font-size: 13px; max-height: 350px; overflow-y: auto;">';

                // --- SECTION NOTIFICATIONS ---
                if (notifications.length > 0) {
                    html_content += `
                        <p style="font-weight: bold; margin-bottom: 6px; color: #d9534f;">
                            🔔 Notifications non lues (${notifications.length})
                        </p>
                        <ul style="padding-left: 18px; margin-bottom: 16px;">
                    `;
                    
                    notifications.forEach(notif => {
                        // Lien vers la notification ou vers le document concerné
                        let link = notif.document_type && notif.document_name 
                            ? `/app/${frappe.router.slug(notif.document_type)}/${notif.document_name}`
                            : `/app/notification-log/${notif.name}`;

                        html_content += `
                            <li style="margin-bottom: 6px;">
                                <a href="${link}" style="font-weight: 500; text-decoration: underline;">
                                    ${notif.subject || notif.name}
                                </a>
                            </li>
                        `;
                    });
                    
                    html_content += '</ul>';
                }

                // --- SECTION NOTES ---
                if (notes.length > 0) {
                    html_content += `
                        <p style="font-weight: bold; margin-bottom: 6px; color: #0275d8;">
                            📌 Notes publiques (${notes.length})
                        </p>
                        <ul style="padding-left: 18px; margin-bottom: 8px;">
                    `;

                    notes.forEach(note => {
                        html_content += `
                            <li style="margin-bottom: 6px;">
                                <a href="/app/note/${note.name}" style="font-weight: 500; text-decoration: underline;">
                                    ${frappe.utils.escape_html(note.title || note.name)}: 
                                </a><br>
				${note.content}
                            </li>
                        `;
                    });

                    html_content += '</ul>';
                }

                html_content += '</div>';

                // 3. Affichage du Popup
                frappe.msgprint({
                    title: __('📋 ALERTS'),
                    indicator: 'orange',
                     size: 'extra-large', // small, large, extra-large 
                    message: html_content,
                    primary_action: {
                        label: __('Voire les Notes'),
                        action() {
                            frappe.set_route('List', 'Note', { 'public': 1, 'notify_on_login': 1, 'notify_on_every_login' : 1 });
                        }
                    }
                });
            });
        });
    }
});
