-- Active: 1768352045999@@192.168.64.22@3306@checkit
import csv
import io
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from PIL import Image
import requests
import re
from urllib.parse import urlparse, parse_qs, unquote

def extract_receipt_content(url):
    """Extract the actual image/PDF from a receipt URL"""
    try:
        # First try direct download
        response = requests.get(url, stream=True)
        content_type = response.headers.get('content-type', '')

        # Check if it's already an image or PDF
        if content_type.startswith('image/') or content_type == 'application/pdf':
            return response.content

        # If not, try to find the embedded image URL in the HTML
        html_content = response.text
        
        # 1. Look for <img style="border:1px solid #ccc; width:100%" src="...">
        img_match = re.search(r'<img[^>]+style="[^"]*border:1px solid #ccc; width:100%"[^>]+src="([^"]+)"', html_content)
        if img_match:
            img_url = img_match.group(1)
            img_response = requests.get(img_url, stream=True)
            return img_response.content

        # 2. Look for <iframe src="https://docs.google.com/viewer?embedded=true&amp;url=...">
        iframe_match = re.search(r'<iframe[^>]+src="([^"]+docs\.google\.com/viewer[^"]+)"', html_content)
        if iframe_match:
            iframe_src = iframe_match.group(1).replace('&amp;', '&')
            parsed_url = urlparse(iframe_src)
            params = parse_qs(parsed_url.query)
            if 'url' in params:
                real_url = params['url'][0]
                res = requests.get(real_url, stream=True)
                return res.content

        # Fallback: try generic URL match
        img_url_match = re.search(r'(https?://[^\s"]+\.(jpg|jpeg|png|pdf)(?:\?[^\s"]+)?)', html_content)
        if img_url_match:
            img_url = img_url_match.group(1)
            img_response = requests.get(img_url, stream=True)
            return img_response.content

        # Fallback: try to find data URL
        data_url_match = re.search(r'data:image/([^;]+);base64,([^\'"]+)', html_content)
        if data_url_match:
            import base64
            return base64.b64decode(data_url_match.group(2))

        raise ValueError("Could not extract image/PDF from URL")

    except Exception as e:
        print(f"Error processing URL {url}: {str(e)}")
        return None

def create_receipts_pdf(csv_file, output_pdf):
    with open(csv_file, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)

        packet = io.BytesIO()
        c = canvas.Canvas(packet, pagesize=letter)
        width, height = letter

        for row in reader:
            if not row['Receipt']:
                continue

            receipt_data = extract_receipt_content(row['Receipt'])
            if not receipt_data:
                continue

            try:
                # Check if content is a PDF (starts with %PDF-)
                if receipt_data.startswith(b'%PDF-'):
                    c.drawString(10, height-20, f"PDF: {row['Timestamp']} - {row['Merchant']}")
                    c.showPage()
                    continue

                # Handle images
                img = Image.open(io.BytesIO(receipt_data))
                img_width, img_height = img.size
                scale_factor = width / img_width
                scaled_height = img_height * scale_factor

                c.drawImage(io.BytesIO(receipt_data), 0, height - scaled_height,
                           width=width, height=scaled_height)

                # Add metadata
                c.setFont("Helvetica", 8)
                text = f"Date: {row['Timestamp']} | Merchant: {row['Merchant']} | Amount: {row['Amount']} {row['Original Currency']}"
                c.drawString(10, height - scaled_height - 20, text)

                c.showPage()

            except Exception as e:
                print(f"Error processing {row['Timestamp']}: {str(e)}")
                continue

        c.save()
        packet.seek(0)
        with open(output_pdf, "wb") as f:
            f.write(packet.getvalue())

if __name__ == "__main__":
    input_csv = "/home/checkit/expenses.csv"  # Change to your CSV file name
    output_pdf = "receipts.pdf"
    create_receipts_pdf(input_csv, output_pdf)
    print(f"PDF created successfully: {output_pdf}")