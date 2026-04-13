# -*- coding: utf-8 -*-
from flask import Flask, send_from_directory, request, jsonify
import csv
import os
from datetime import datetime
import uuid
import webbrowser
import threading
import socket

app = Flask(__name__, static_folder='.', static_url_path='')

# Create required folders
os.makedirs('photos', exist_ok=True)
os.makedirs('videos', exist_ok=True)
os.makedirs('customer_photos', exist_ok=True)
os.makedirs('emirates_id_front', exist_ok=True)
os.makedirs('emirates_id_back', exist_ok=True)

# ====================== CSV FILES & HEADERS ======================
CSV_FILES = {
    'properties.csv': 'id,title,property_type,category,full_address,city,bedrooms,bathrooms,area_sqft,sale_price,per_sqft_price,monthly_rent,seller_name,seller_phone,description,listed_date,photos,videos,amenities,documents',
    'addons.csv': 'property_type,Apartment,Villa,Townhouse,Penthouse,Office,Shop,Warehouse\ncategory,Sale,Rent',
    'amenities.csv': 'property_id,amenity',
    'managedocs.csv': 'property_id,document',
    # NEW: Customers CSV
    'customers.csv': 'customer_id,name,phone,email,address,age,budget_aed,preferred_type,preferred_category,interested_properties,client_since,total_invested_aed,notes,photo_filename,eid_front_filename,eid_back_filename,added_date'
}

for file, header in CSV_FILES.items():
    if not os.path.exists(file):
        with open(file, 'w', newline='', encoding='utf-8') as f:
            f.write(header + '\n')

# ====================== ROUTES ======================
@app.route('/')
def landing():
    return send_from_directory('.', 'landingpage.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory('.', filename)

# Get property types & categories
@app.route('/api/addons')
def get_addons():
    with open('addons.csv', encoding='utf-8') as f:
        lines = f.readlines()
        return jsonify({
            'property_types': lines[0].strip().split(',')[1:],
            'categories': lines[1].strip().split(',')[1:]
        })

# Submit Property
@app.route('/api/submit-property', methods=['POST'])
def submit_property():
    try:
        prop_id = str(uuid.uuid4())[:8]
        photo_files = []
        for file in request.files.getlist('photos'):
            if file and file.filename:
                ext = file.filename.rsplit('.', 1)[-1].lower()
                filename = f"{prop_id}_{uuid.uuid4().hex[:8]}.{ext}"
                file.save(os.path.join('photos', filename))
                photo_files.append(filename)

        video_files = []
        for file in request.files.getlist('videos'):
            if file and file.filename:
                ext = file.filename.rsplit('.', 1)[-1].lower()
                filename = f"{prop_id}_{uuid.uuid4().hex[:8]}.{ext}"
                file.save(os.path.join('videos', filename))
                video_files.append(filename)

        amenities_list = [item.strip() for item in request.form.getlist('amenities[]') if item.strip()]
        documents_list = [item.strip() for item in request.form.getlist('documents[]') if item.strip()]

        data = {
            'id': prop_id,
            'title': request.form['title'],
            'property_type': request.form['property_type'],
            'category': request.form['category'],
            'full_address': request.form['full_address'],
            'city': request.form['city'],
            'bedrooms': request.form.get('bedrooms', ''),
            'bathrooms': request.form.get('bathrooms', ''),
            'area_sqft': request.form.get('area_sqft', ''),
            'sale_price': request.form.get('sale_price', ''),
            'per_sqft_price': request.form.get('per_sqft_price', ''),
            'monthly_rent': request.form.get('monthly_rent', ''),
            'seller_name': request.form.get('seller_name', ''),
            'seller_phone': request.form.get('seller_phone', ''),
            'description': request.form.get('description', ''),
            'listed_date': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'photos': '|'.join(photo_files),
            'videos': '|'.join(video_files),
            'amenities': '|'.join(amenities_list),
            'documents': '|'.join(documents_list)
        }

        with open('properties.csv', 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=data.keys())
            if os.stat('properties.csv').st_size == 0:
                writer.writeheader()
            writer.writerow(data)

        return jsonify({'success': True, 'message': 'Property added successfully!', 'id': prop_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# ====================== CUSTOMER MANAGEMENT ======================
@app.route('/api/submit-customer', methods=['POST'])
def submit_customer():
    try:
        cust_id = "C" + str(uuid.uuid4())[:8].upper()

        # Handle file uploads
        photo_file = request.files.get('photo')
        eid_front = request.files.get('eid_front')
        eid_back = request.files.get('eid_back')

        photo_filename = ""
        eid_front_filename = ""
        eid_back_filename = ""

        if photo_file and photo_file.filename:
            ext = photo_file.filename.rsplit('.', 1)[-1].lower()
            photo_filename = f"{cust_id}_photo.{ext}"
            photo_file.save(os.path.join('customer_photos', photo_filename))

        if eid_front and eid_front.filename:
            ext = eid_front.filename.rsplit('.', 1)[-1].lower()
            eid_front_filename = f"{cust_id}_eid_front.{ext}"
            eid_front.save(os.path.join('emirates_id_front', eid_front_filename))

        if eid_back and eid_back.filename:
            ext = eid_back.filename.rsplit('.', 1)[-1].lower()
            eid_back_filename = f"{cust_id}_eid_back.{ext}"
            eid_back.save(os.path.join('emirates_id_back', eid_back_filename))

        # Interested properties (can be multiple, sent as list or comma-separated)
        interested = request.form.get('interested_properties', '')
        interested_list = [p.strip() for p in interested.split(',') if p.strip()]
        interested_str = '|'.join(interested_list)

        customer_data = {
            'customer_id': cust_id,
            'name': request.form['name'],
            'phone': request.form.get('phone', ''),
            'email': request.form.get('email', ''),
            'address': request.form.get('address', ''),
            'age': request.form.get('age', ''),
            'budget_aed': request.form.get('budget_aed', ''),
            'preferred_type': request.form.get('preferred_type', ''),
            'preferred_category': request.form.get('preferred_category', ''),
            'interested_properties': interested_str,
            'client_since': request.form.get('client_since', datetime.now().strftime('%Y-%m-%d')),
            'total_invested_aed': request.form.get('total_invested_aed', '0'),
            'notes': request.form.get('notes', ''),
            'photo_filename': photo_filename,
            'eid_front_filename': eid_front_filename,
            'eid_back_filename': eid_back_filename,
            'added_date': datetime.now().strftime('%Y-%m-%d %H:%M')
        }

        with open('customers.csv', 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=customer_data.keys())
            if os.stat('customers.csv').st_size == 0:
                writer.writeheader()
            writer.writerow(customer_data)

        return jsonify({
            'success': True,
            'message': 'Customer added successfully!',
            'customer_id': cust_id
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# Optional: Get all customers (for admin panel later)
@app.route('/api/customers')
def get_customers():
    customers = []
    if os.path.exists('customers.csv'):
        with open('customers.csv', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                customers.append(row)
    return jsonify(customers)


# Optional: Get all properties (for customer form dropdowns)
@app.route('/api/properties-list')
def get_properties_list():
    properties = []
    if os.path.exists('properties.csv'):
        with open('properties.csv', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                properties.append({
                    'id': row['id'],
                    'title': row['title'],
                    'type': row['property_type'],
                    'category': row['category'],
                    'price': row['sale_price'] or row['monthly_rent']
                })
    return jsonify(properties)


# ====================== LAN ACCESS FEATURE ======================
def open_browser(port=5000):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except:
        local_ip = "127.0.0.1"
    url = f'http://{local_ip}:{port}'
    print(f"\nSERVER RUNNING AT: {url} (Open this on your PHONE)\n")
    webbrowser.open(url)

# ====================== RUN SERVER ======================
if __name__ == '__main__':
    print("SERENIA REM – Eminent Real Estate (LAN + Customers Enabled)")
    threading.Thread(target=open_browser, args=(5000,), daemon=True).start()
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)