from flask import Flask, render_template, request, jsonify, send_file, session, redirect, url_for
from pymongo import MongoClient
from datetime import datetime, timedelta
import os
from bson import ObjectId
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
import io
from werkzeug.utils import secure_filename
import hashlib
import webbrowser
import threading
import time

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-this-in-production'

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---------- MongoDB setup ----------
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/emi_app")
client = MongoClient(MONGO_URI)
db = client['emi_app']
applications_col = db['applications']
admin_col = db['admin_users']

# ---------- Admin Credentials (Initialize if not exists) ----------
def init_admin_user():
    if admin_col.count_documents({}) == 0:
        # Create default admin user with new credentials
        admin_user = {
            "username": "Ganesh",
            "password": hashlib.sha256("Ganesh@123".encode()).hexdigest(),  # hashed password
            "email": "admin@bikeemi.com",
            "created_at": datetime.utcnow(),
            "role": "superadmin"
        }
        admin_col.insert_one(admin_user)
        print("Default admin user created: Ganesh/Ganesh@123")

init_admin_user()

# ---------- Bike master data ----------
bikes = {
    "Yamaha": {
        "R15": ["R15 V4", "R15M"],
        "MT-15": ["MT-15 V2"]
    },
    "Royal Enfield": {
        "Classic 350": ["Redditch", "Halcyon", "Chrome"],
        "Hunter 350": ["Retro", "Metro", "Rebel"],
        "Continental GT 650": ["Standard"]
    },
    "Honda": {
        "Shine": ["Drum", "Disc"],
        "SP 125": ["Drum", "Disc"]
    },
    "KTM": {
        "Duke 200": ["Standard"],
        "Duke 390": ["Standard"]
    },
    "Bajaj": {
        "Pulsar NS200": ["Standard"],
        "Dominar 400": ["Standard"]
    }
}

# ---------- Detailed info per model with multiple images ----------
bike_info = {
    # Royal Enfield
    "Hunter 350": {
        "name": "Royal Enfield Hunter 350",
        "price": "₹1.38 - ₹1.67 Lakh*",
        "emi_start": "₹4,612/month",
        "engine": "349cc single-cylinder air-cooled J-series engine",
        "highlights": [
            "Most affordable Royal Enfield bike in India",
            "Lightest RE bike with nimble handling",
            "Dual-channel ABS and semi-digital console",
            "17-inch wheels front & rear (city-friendly)",
            "Youthful colour schemes"
        ],
        "offers": "Hurry up to lock festive offers!",
        "images": [
            "https://imgd.aeplcdn.com/1280x720/n/cw/ec/201293/hunter-350-2025-right-side-view-5.jpeg?isig=0",
            "https://images.hindustantimes.com/auto/img/2023/04/07/1600x900/Royal_Enfield_Hunter_Scrambler_4_1680861514687_1680861562478_1680861562478.webp",
            "https://royalenfield.com.au/wp-content/uploads/2022/08/Hunter-Hero-Red-Right.png"
        ]
    },
    "Classic 350": {
        "name": "Royal Enfield Classic 350",
        "price": "₹1.38 - ₹1.67 Lakh*",
        "emi_start": "₹4,612/month",
        "engine": "349 cc",
        "power": "20.21 PS",
        "torque": "27 Nm",
        "mileage": "36.2 kmpl",
        "kerb_weight": "181 kg",
        "brakes": "Double Disc",
        "highlights": [
            "Most affordable Royal Enfield bike in India",
            "Lightweight and robust",
            "Dual-channel ABS, semi-digital console",
            "Classic retro styling"
        ],
        "top_features": [
            "Comfortable seat for long rides",
            "Fuel efficient engine",
            "Reliable and easy maintenance"
        ],
        "app_features": [
            "Tripper Navigation Pod",
            "Semi-digital instrument cluster"
        ],
        "standout_features": [
            "Retro look with modern tech",
            "17-inch wheels for stability"
        ],
        "offers": "Festive discounts available!",
        "images": [
            "https://imgd.aeplcdn.com/664x374/n/cw/ec/183389/classic-350-right-front-three-quarter-2.jpeg?isig=0&q=80",
            "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQj2BGsYEglk2gGqXm4sc98Jg8SMznNxA_2cw&s",
            "https://imgd.aeplcdn.com/1280x720/n/cw/ec/183389/classic-350-right-side-view-62.jpeg?isig=0"
        ]
    },
    "Continental GT 650": {
        "name": "Royal Enfield Continental GT 650",
        "price": "₹3.50 – ₹3.78 Lakh*",
        "emi_start": "₹10,943/month",
        "engine": "647.95 cc air-cooled parallel-twin",
        "power": "47.4 PS @ 7250 rpm",
        "torque": "52.3 Nm @ 5150 rpm",
        "mileage": "27 kmpl",
        "kerb_weight": "212 kg",
        "brakes": "Dual Disc with ABS",
        "fuel_tank": "12.5 L",
        "top_speed": "170 km/h",
        "highlights": [
            "Cafe Racer styling with single seat",
            "Dual-channel ABS",
            "Smooth twin-cylinder engine",
            "Modern semi-digital instrument cluster"
        ],
        "top_features": [
            "Cafe Racer aesthetics with clip-on handlebars",
            "Stable handling for both city and highway rides",
            "Classic yet modern design"
        ],
        "app_features": [
            "Semi-digital instrument cluster",
            "Essential riding info display"
        ],
        "standout_features": [
            "Classic cafe racer styling",
            "Dual-channel ABS for safety",
            "Smooth power delivery from twin-cylinder engine"
        ],
        "offers": "EMI starts from ₹10,943/month for 36 months at 6% interest. Down payment ~₹40,000.",
        "images": [
            "https://images.hindustantimes.com/auto/img/2023/04/08/1600x900/GT_13_1_1680938176428_1680938186908_1680938186908.jpeg",
            "https://imgd.aeplcdn.com/1280x720/n/cw/ec/49656/continental-gt-right-side-view-12.png?isig=0&q=100",
            "https://imgd.aeplcdn.com/1056x594/n/zp6pseb_1777219.jpg?q=80"
        ]
    },
    # Yamaha
    "R15 V4": {
        "name": "Yamaha R15 V4",
        "price": "₹1.83 - ₹1.88 Lakh*",
        "emi_start": "₹5,800/month",
        "engine": "155cc liquid-cooled engine with VVA",
        "highlights": [
            "Sporty supersport-inspired design",
            "Slipper clutch, Variable Valve Actuation",
            "Dual-channel ABS",
            "Fully digital instrument cluster"
        ],
        "offers": "Limited period Diwali discount available!",
        "images": [
            "https://imgd.aeplcdn.com/1280x720/n/cw/ec/209893/r15-right-side-view.jpeg?isig=0",
            "https://imgd.aeplcdn.com/1280x720/n/bw/models/colors/yamaha-select-model-metallic-red-1704802630538.png",
            "https://imgd.aeplcdn.com/1056x594/n/51uuehb_1868337.jpg?q=80"
        ]
    },
    "MT-15 V2": {
        "name": "Yamaha MT-15 V2",
        "price": "₹1.60 - ₹1.70 Lakh*",
        "emi_start": "₹5,100/month",
        "engine": "155cc single cylinder, liquid-cooled",
        "highlights": ["Naked streetfighter styling", "Good urban handling", "Digital console"],
        "offers": "Occasional bank cashback offers.",
        "images": [
            "https://imgd.aeplcdn.com/476x268/bw/models/yamaha-mt-15-bs-vi20200204191522.jpg",
            "https://imgd.aeplcdn.com/664x374/n/cw/ec/115871/mt-15-v2-right-front-three-quarter-3.jpeg?isig=0&q=80",
            "https://imgd.aeplcdn.com/664x374/n/cw/ec/1/versions/yamaha-mt-15-standard-20241759582770305.jpg?q=80"
        ]
    },
    # Honda
    "Shine": {
        "name": "Honda Shine",
        "price": "₹78,000 - ₹83,000*",
        "emi_start": "₹2,600/month",
        "engine": "125cc air-cooled single cylinder",
        "highlights": ["Reliable commuter", "Good fuel efficiency", "Low maintenance"],
        "offers": "Festive discounts may apply.",
        "images": [
            "https://imgd.aeplcdn.com/664x374/n/ppdtkgb_1848454.jpg?q=80",
            "https://5.imimg.com/data5/JF/ZF/KZ/GLADMIN-74320490/2-500x500.png",
            "https://cdn.bikedekho.com/processedimages/honda/shine-bs6/source/shine-bs6649193c1c79aa.jpg?imwidth=412&impolicy=resize"
        ]
    },
    "SP 125": {
        "name": "Honda SP 125",
        "price": "₹84,000 - ₹90,000*",
        "emi_start": "₹2,700/month",
        "engine": "124cc air-cooled single cylinder",
        "highlights": ["Modern styling", "Good mileage", "Disc and drum options"],
        "offers": "Easy finance options available.",
        "images": [
            "https://imgd.aeplcdn.com/664x374/n/b35v6hb_1880993.jpg?q=80",
            "https://imgd.aeplcdn.com/664x374/n/cw/ec/127607/splendor-plus-xtec-right-front-three-quarter-5.jpeg?isig=0&q=80",
        ]
    },
    # KTM
    "Duke 200": {
        "name": "KTM Duke 200",
        "price": "₹1.95 - ₹2.05 Lakh*",
        "emi_start": "₹6,500/month",
        "engine": "199.5cc single-cylinder, liquid-cooled",
        "highlights": ["Naked street bike", "Premium suspension", "LED lighting"],
        "offers": "Special KTM financing available",
        "images": [
            "https://img.autocarindia.com/ExtraImages/20230531011901_KTM2.jpg?w=700&c=1",
            "https://images.cnbctv18.com/wp-content/uploads/2023/06/shutterstock_2241144449.jpg?impolicy=website&width=1200&height=900"
        ]
    },
    # Bajaj
    "Pulsar NS200": {
        "name": "Bajaj Pulsar NS200",
        "price": "₹1.42 - ₹1.50 Lakh*",
        "emi_start": "₹4,750/month",
        "engine": "199.5cc single-cylinder, liquid-cooled",
        "highlights": ["Sporty design", "Good performance", "Value for money"],
        "offers": "Bajaj Finance special rates",
        "images": [
            "https://images.financialexpressdigital.com/2020/05/bajaj-pulsar-ns200-660.jpg",
            "https://imgd.aeplcdn.com/664x374/n/bw/models/colors/bajaj-select-model-pewter-grey-1709101653302.png?q=80"
        ]
    }
}

# ---------- Popular bikes for sidebar ----------
popular_bikes = [
    {"name": "Hunter 350", "brand": "Royal Enfield", "image": "https://images.91wheels.com/assets/b_images/main/models/profile/profile1749558013.jpg?w=600&q=60"},
    {"name": "Classic 350", "brand": "Royal Enfield", "image": "https://images.hindustantimes.com/auto/img/2024/02/03/600x338/2023_Royal_Enfield_Bullet_350_1693620256587_1706956144033.png"},
    {"name": "R15 V4", "brand": "Yamaha", "image": "https://imgd.aeplcdn.com/1056x594/n/bw/models/colors/yamaha-select-model-racing-blue-1575873052608.jpg?q=80&wm=3"},
    {"name": "MT-15 V2", "brand": "Yamaha", "image": "https://imgd.aeplcdn.com/1056x594/bw/models/yamaha-mt-15-bs-vi20200204191522.jpg?q=80&wm=3"},
    {"name": "Duke 200", "brand": "KTM", "image": "https://img.autocarindia.com/ExtraImages/20230531011901_KTM2.jpg?w=700&c=1"},
    {"name": "Pulsar NS200", "brand": "Bajaj", "image": "https://images.financialexpressdigital.com/2020/05/bajaj-pulsar-ns200-660.jpg"}
]

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ---------- User Routes ----------
@app.route('/')
def index():
    return render_template('index.html', bikes=bikes, popular_bikes=popular_bikes)

@app.route('/bike_info', methods=['POST'])
def get_bike_info():
    data = request.get_json()
    model = data.get('model')
    info = bike_info.get(model)
    if not info:
        for key in bike_info:
            if model and model.lower() in key.lower():
                info = bike_info[key]
                break
    if info:
        return jsonify(info)
    return jsonify({"error": "Bike information not found."}), 404

@app.route('/calculate', methods=['POST'])
def calculate():
    data = request.get_json()
    try:
        loan_amount = float(data['loan_amount'])
        months = int(data['months'])
        rate = float(data.get('rate', 8))
    except:
        return jsonify({"error": "Invalid input"}), 400

    if months <= 0:
        return jsonify({"error": "Months must be > 0"}), 400

    r = rate / (12 * 100)
    emi = (loan_amount * r * (1 + r) ** months) / ((1 + r) ** months - 1) if r != 0 else loan_amount / months
    total_amount = emi * months
    interest_amount = total_amount - loan_amount

    return jsonify({
        "emi": round(emi, 2),
        "interest": round(interest_amount, 2),
        "total": round(total_amount, 2),
        "rate": rate
    })

@app.route('/save_application', methods=['POST'])
def save_application():
    try:
        data = request.form.to_dict()
        files = request.files
        
        required_fields = ['name','phone','email','brand','model','variant','loan_amount','months','emi','interest','total','salary','aadhar_number','driving_license']
        
        # Validate required fields
        if not all(k in data for k in required_fields):
            return jsonify({"error": "Missing required fields"}), 400

        # Handle file uploads
        uploaded_files = {}
        for file_type in ['aadhar', 'driving_license', 'salary_slip']:
            if file_type in files:
                file = files[file_type]
                if file and allowed_file(file.filename):
                    filename = secure_filename(f"{data['aadhar_number']}_{file_type}_{file.filename}")
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(file_path)
                    uploaded_files[file_type] = filename

        # Create application record with proper data types
        record = {
            "name": data['name'],
            "phone": data['phone'],
            "email": data['email'],
            "brand": data['brand'],
            "model": data['model'],
            "variant": data['variant'],
            "loan_amount": float(data['loan_amount']),
            "months": int(data['months']),
            "emi": float(data['emi']),
            "interest": float(data['interest']),
            "total": float(data['total']),
            "salary": float(data['salary']),
            "aadhar_number": data['aadhar_number'],
            "driving_license": data['driving_license'],
            "uploaded_files": uploaded_files,
            "applied_at": datetime.utcnow(),
            "status": "pending",
            "assigned_to": None,
            "notes": ""
        }

        # Insert into MongoDB
        res = applications_col.insert_one(record)
        return jsonify({
            "status": "success", 
            "id": str(res.inserted_id),
            "message": "Application submitted successfully!"
        })
        
    except Exception as e:
        return jsonify({"error": f"Database error: {str(e)}"}), 500

@app.route('/generate_pdf/<application_id>')
def generate_pdf(application_id):
    try:
        # Fetch application data
        application = applications_col.find_one({"_id": ObjectId(application_id)})
        if not application:
            return jsonify({"error": "Application not found"}), 404

        # Create PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            textColor=colors.darkblue
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=12,
            spaceAfter=12,
            textColor=colors.darkblue
        )
        
        normal_style = styles["Normal"]
        
        # Content
        content = []
        
        # Title
        content.append(Paragraph("Bike Loan Application Details", title_style))
        content.append(Spacer(1, 20))
        
        # Personal Information
        content.append(Paragraph("Personal Information", heading_style))
        personal_data = [
            ["Name:", application['name']],
            ["Phone:", application['phone']],
            ["Email:", application['email']],
            ["Aadhar Number:", application['aadhar_number']],
            ["Driving License:", application['driving_license']],
            ["Monthly Salary:", f"₹{application['salary']:,.2f}"]
        ]
        personal_table = Table(personal_data, colWidths=[150, 200])
        personal_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(personal_table)
        content.append(Spacer(1, 20))
        
        # Bike Information
        content.append(Paragraph("Bike Details", heading_style))
        bike_data = [
            ["Brand:", application['brand']],
            ["Model:", application['model']],
            ["Variant:", application['variant']]
        ]
        bike_table = Table(bike_data, colWidths=[150, 200])
        bike_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgreen),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(bike_table)
        content.append(Spacer(1, 20))
        
        # Loan Information
        content.append(Paragraph("Loan Details", heading_style))
        loan_data = [
            ["Loan Amount:", f"₹{application['loan_amount']:,.2f}"],
            ["Loan Tenure:", f"{application['months']} months"],
            ["Interest Rate:", "8%"],
            ["Monthly EMI:", f"₹{application['emi']:,.2f}"],
            ["Total Interest:", f"₹{application['interest']:,.2f}"],
            ["Total Payable:", f"₹{application['total']:,.2f}"]
        ]
        loan_table = Table(loan_data, colWidths=[150, 200])
        loan_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.orange),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(loan_table)
        content.append(Spacer(1, 20))
        
        # Application Details
        content.append(Paragraph("Application Details", heading_style))
        app_data = [
            ["Application ID:", application_id],
            ["Applied Date:", application['applied_at'].strftime("%Y-%m-%d %H:%M:%S")],
            ["Status:", application['status'].title()]
        ]
        app_table = Table(app_data, colWidths=[150, 200])
        app_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.purple),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(app_table)
        
        # Build PDF
        doc.build(content)
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"bike_loan_application_{application_id}.pdf",
            mimetype='application/pdf'
        )
        
    except Exception as e:
        return jsonify({"error": f"PDF generation failed: {str(e)}"}), 500

# ---------- Admin Routes ----------
@app.route('/admin')
def admin_login_page():
    if 'admin_logged_in' in session:
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_login.html')

@app.route('/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    # Find admin user
    admin_user = admin_col.find_one({"username": username})
    
    if admin_user and admin_user['password'] == hashlib.sha256(password.encode()).hexdigest():
        session['admin_logged_in'] = True
        session['admin_username'] = username
        session['admin_role'] = admin_user['role']
        return jsonify({"status": "success", "message": "Login successful"})
    else:
        return jsonify({"status": "error", "message": "Invalid credentials"}), 401

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login_page'))
    return render_template('admin_dashboard.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('admin_login_page'))

@app.route('/admin/api/applications')
def get_applications():
    if 'admin_logged_in' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    # Get filter parameters
    status = request.args.get('status', 'all')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    
    # Build query
    query = {}
    if status != 'all':
        query['status'] = status
    
    # Get applications with pagination
    skip = (page - 1) * per_page
    applications = list(applications_col.find(query).sort("applied_at", -1).skip(skip).limit(per_page))
    
    # Convert ObjectId to string and format dates
    for app in applications:
        app['_id'] = str(app['_id'])
        app['applied_at'] = app['applied_at'].strftime("%Y-%m-%d %H:%M:%S")
        if 'assigned_to' not in app:
            app['assigned_to'] = None
    
    # Get total count for pagination
    total = applications_col.count_documents(query)
    
    return jsonify({
        "applications": applications,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    })

@app.route('/admin/api/application/<application_id>')
def get_application(application_id):
    if 'admin_logged_in' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        application = applications_col.find_one({"_id": ObjectId(application_id)})
        if not application:
            return jsonify({"error": "Application not found"}), 404
        
        application['_id'] = str(application['_id'])
        application['applied_at'] = application['applied_at'].strftime("%Y-%m-%d %H:%M:%S")
        
        return jsonify(application)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/admin/api/application/<application_id>/update', methods=['POST'])
def update_application(application_id):
    if 'admin_logged_in' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        data = request.get_json()
        update_data = {}
        
        if 'status' in data:
            update_data['status'] = data['status']
        if 'assigned_to' in data:
            update_data['assigned_to'] = data['assigned_to']
        if 'notes' in data:
            update_data['notes'] = data['notes']
        
        result = applications_col.update_one(
            {"_id": ObjectId(application_id)},
            {"$set": update_data}
        )
        
        if result.modified_count > 0:
            return jsonify({"status": "success", "message": "Application updated successfully"})
        else:
            return jsonify({"error": "No changes made"}), 400
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/admin/api/stats')
def admin_stats():
    if 'admin_logged_in' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        # Total applications
        total_applications = applications_col.count_documents({})
        
        # Applications by status
        status_stats = list(applications_col.aggregate([
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]))
        
        # Applications by brand
        brand_stats = list(applications_col.aggregate([
            {"$group": {"_id": "$brand", "count": {"$sum": 1}}}
        ]))
        
        # Total loan amount
        total_loan_result = applications_col.aggregate([
            {"$group": {"_id": None, "total": {"$sum": "$loan_amount"}}}
        ])
        total_loan_amount = list(total_loan_result)[0]['total'] if total_loan_result else 0
        
        # Recent applications (last 7 days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        recent_applications = applications_col.count_documents({
            "applied_at": {"$gte": week_ago}
        })
        
        return jsonify({
            "total_applications": total_applications,
            "status_stats": status_stats,
            "brand_stats": brand_stats,
            "total_loan_amount": total_loan_amount,
            "recent_applications": recent_applications
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def open_browser():
    """Open the browser automatically after a short delay"""
    def open_url():
        time.sleep(1.5)  # Wait for Flask to start
        webbrowser.open_new('http://localhost:5000')
    
    threading.Thread(target=open_url).start()

# Add error handler for MongoDB connection
@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Database connection failed. Please check if MongoDB is running."}), 500

if __name__ == '__main__':
    # Open browser automatically
    open_browser()
    
    app.run(debug=True, host='0.0.0.0', port=5000)