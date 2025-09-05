from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from sqlalchemy import Enum
from datetime import datetime
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'supersecretkey')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URI', 'mysql+pymysql://root:Geeta@2003@localhost/lost_found_db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'  # Folder to store uploaded images

# Ensure the upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

# Secret code for admin signup
ADMIN_SECRET_CODE = os.getenv('ADMIN_SECRET_CODE', 'MY_SECRET_CODE')

# Define User Model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

# Define Admin Model
class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(255), nullable=False)

# Define Lost & Found Item Models
class LostItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    lost_date = db.Column(db.Date, nullable=False)
    lost_location = db.Column(db.String(255), nullable=False)
    status = db.Column(Enum('pending', 'claimed', 'rejected', name='lost_status'), default='pending')
    claimed_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # Track who claimed the item
    picture = db.Column(db.String(255), nullable=True)  # Path to the uploaded image

class FoundItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    found_date = db.Column(db.Date, nullable=False)
    found_location = db.Column(db.String(255), nullable=False)
    status = db.Column(Enum('unclaimed', 'matched', 'returned', name='found_status'), default='unclaimed')
    claimed_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # Track who claimed the item
    picture = db.Column(db.String(255), nullable=True)  # Path to the uploaded image

# Home Page
@app.route('/')
def home():
    return render_template('index.html')

# Signup Route
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')
        account_type = request.form['account_type']

        # If user selects Admin, validate the secret code
        if account_type == "admin":
            secret_code = request.form.get('secret_code', '')
            if secret_code != ADMIN_SECRET_CODE:
                flash("Invalid Admin Secret Code!", "danger")
                return redirect(url_for('signup'))

            # Create Admin
            new_admin = Admin(username=name, password=password)
            db.session.add(new_admin)
            db.session.commit()
            flash("Admin account created successfully!", "success")
            return redirect(url_for('login'))

        # Create Regular User
        new_user = User(name=name, email=email, password=password)
        db.session.add(new_user)
        db.session.commit()
        flash("User account created successfully!", "success")
        return redirect(url_for('login'))

    return render_template('signup.html')

# Login Route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_or_username = request.form['email_or_username']
        password = request.form['password']

        # Check if it's an admin
        admin = Admin.query.filter_by(username=email_or_username).first()
        if admin and bcrypt.check_password_hash(admin.password, password):
            session['admin_id'] = admin.id
            flash('Admin login successful!', 'success')
            return redirect(url_for('admin_dashboard'))

        # Check if it's a regular user
        user = User.query.filter_by(email=email_or_username).first()
        if user and bcrypt.check_password_hash(user.password, password):
            session['user_id'] = user.id
            flash('Login successful!', 'success')
            return redirect(url_for('home'))

        flash('Invalid credentials', 'danger')
    return render_template('login.html')

# Admin Dashboard
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_id' not in session:
        flash('Please login as admin first!', 'danger')
        return redirect(url_for('login'))

    # Fetch all lost and found items
    lost_items = LostItem.query.all()
    found_items = FoundItem.query.all()
    return render_template('admin_dashboard.html', lost_items=lost_items, found_items=found_items)

# Report Lost Item
@app.route('/lost', methods=['GET', 'POST'])
def lost_items():
    if request.method == 'POST':
        if 'user_id' not in session:
            flash('Please login first!', 'danger')
            return redirect(url_for('login'))

        try:
            # Handle file upload
            picture = request.files.get('picture')
            if picture and picture.filename:
                filename = f"lost_{datetime.now().strftime('%Y%m%d%H%M%S')}_{picture.filename}"
                picture_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                picture.save(picture_path)
            else:
                picture_path = None

            # Create new lost item
            new_item = LostItem(
                user_id=session['user_id'],
                item_name=request.form['item_name'],
                description=request.form['description'],
                lost_date=datetime.strptime(request.form['lost_date'], '%Y-%m-%d').date(),
                lost_location=request.form['lost_location'],
                picture=picture_path  # Save the file path
            )
            db.session.add(new_item)
            db.session.commit()
            flash('Lost item reported successfully!', 'success')
            return redirect(url_for('lost_items'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred. Please try again.', 'danger')
            return redirect(url_for('lost_items'))

    # Pagination for lost items
    page = request.args.get('page', 1, type=int)
    items = LostItem.query.paginate(page=page, per_page=10)
    return render_template('lost_items.html', items=items)

# Report Found Item
@app.route('/found', methods=['GET', 'POST'])
def found_items():
    if request.method == 'POST':
        if 'user_id' not in session:
            flash('Please login first!', 'danger')
            return redirect(url_for('login'))

        try:
            # Handle file upload
            picture = request.files.get('picture')
            if picture and picture.filename:
                filename = f"found_{datetime.now().strftime('%Y%m%d%H%M%S')}_{picture.filename}"
                picture_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                picture.save(picture_path)
            else:
                picture_path = None

            # Create new found item
            new_item = FoundItem(
                user_id=session['user_id'],
                item_name=request.form['item_name'],
                description=request.form['description'],
                found_date=datetime.strptime(request.form['found_date'], '%Y-%m-%d').date(),
                found_location=request.form['found_location'],
                picture=picture_path  # Save the file path
            )
            db.session.add(new_item)
            db.session.commit()
            flash('Found item reported successfully!', 'success')
            return redirect(url_for('found_items'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred. Please try again.', 'danger')
            return redirect(url_for('found_items'))

    # Pagination for found items
    page = request.args.get('page', 1, type=int)
    items = FoundItem.query.paginate(page=page, per_page=10)
    return render_template('found_items.html', items=items)

# Claim Lost Item
@app.route('/claim_lost_item/<int:item_id>', methods=['POST'])
def claim_lost_item(item_id):
    if 'user_id' not in session:
        flash('Please login first!', 'danger')
        return redirect(url_for('login'))

    try:
        item = LostItem.query.get_or_404(item_id)
        item.claimed_by = session['user_id']
        item.status = 'claimed'
        db.session.commit()
        flash('Item claimed successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred. Please try again.', 'danger')
    
    return redirect(url_for('lost_items'))

# Logout Route
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('admin_id', None)
    flash('Logged out successfully!', 'info')
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Create database tables
    app.run(debug=True)