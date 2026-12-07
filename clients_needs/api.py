import base64
from io import BytesIO
import qrcode
import frappe

@frappe.whitelist()
def get_qrcode(data):
    # Récupérer le document de la facture
    #doc = frappe.get_doc("Sales Invoice", invoice_name)
    
    # Définir les données à encoder (ex: Nom, Client, Montant total, Date, NIF si besoin)
    data_to_encode = data
    
    # Générer le QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(data_to_encode)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convertir l'image en format Base64 pour l'intégrer dans le HTML
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
    
    return f"data:image/png;base64,{img_str}"
