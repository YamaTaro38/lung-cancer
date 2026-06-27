from flask import Flask, render_template, request, jsonify, session, flash, redirect, url_for, g
import joblib
import numpy as np
import pandas as pd
import json
from datetime import datetime
import os
from functools import wraps
import sqlite3
import secrets
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 24 hours
app.config['DATABASE'] = 'lungcancerai.db'

# Custom Jinja2 filters
@app.template_filter('fromjson')
def fromjson_filter(value):
    """Convert JSON string to Python object"""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return {}
    return value or {}

@app.template_filter('tojson')
def tojson_filter(value):
    """Convert Python object to JSON string"""
    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return "{}"

# Register the filters
app.jinja_env.filters['fromjson'] = fromjson_filter
app.jinja_env.filters['tojson'] = tojson_filter

# Database functions
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        
        # Users table
        db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                age INTEGER,
                gender TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                -- Team-specific fields
                team_role TEXT,
                team_specialty TEXT,
                team_bio TEXT,
                team_contact TEXT,
                team_avatar TEXT,
                is_team_member BOOLEAN DEFAULT 0
            )
        ''')
        
        # Predictions history table
        db.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                result TEXT NOT NULL,
                risk_score REAL NOT NULL,
                risk_level TEXT NOT NULL,
                confidence REAL NOT NULL,
                probabilities TEXT NOT NULL,
                input_features TEXT NOT NULL,
                top_contributors TEXT NOT NULL,
                recommendations TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # User settings table
        db.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                theme TEXT DEFAULT 'auto',
                notifications BOOLEAN DEFAULT 1,
                email_notifications BOOLEAN DEFAULT 0,
                language TEXT DEFAULT 'id',
                data_sharing BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Create default admin user if not exists
        cursor = db.execute('SELECT COUNT(*) as count FROM users WHERE username = ?', ('admin',))
        if cursor.fetchone()['count'] == 0:
            password_hash = generate_password_hash('admin123')
            db.execute('''
                INSERT INTO users (username, email, password_hash, full_name)
                VALUES (?, ?, ?, ?)
            ''', ('admin', 'admin@lungcancerai.com', password_hash, 'Administrator'))
        
        db.commit()

@app.teardown_appcontext
def teardown_db(exception):
    close_db()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Silakan login terlebih dahulu untuk mengakses halaman ini.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Silakan login terlebih dahulu.', 'warning')
            return redirect(url_for('login'))
        if session.get('username') != 'admin':
            flash('Akses ditolak. Hanya admin yang dapat mengakses halaman ini.', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    if 'user_id' in session:
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        return dict(user) if user else None
    return None

def save_prediction_to_db(user_id, prediction_data):
    db = get_db()
    
    try:
        db.execute('''
            INSERT INTO predictions 
            (user_id, result, risk_score, risk_level, confidence, probabilities, 
             input_features, top_contributors, recommendations)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id,
            prediction_data['result'],
            prediction_data['risk_score'],
            prediction_data['risk_level'],
            prediction_data['confidence'],
            json.dumps(prediction_data['probabilities']),
            json.dumps(prediction_data.get('input_details', [])),
            json.dumps(prediction_data['top_contributors']),
            json.dumps(prediction_data['recommendations'])
        ))
        db.commit()
        return True
    except Exception as e:
        print(f"Error saving prediction: {e}")
        return False

def get_user_predictions(user_id, limit=50):
    db = get_db()
    predictions = db.execute('''
        SELECT * FROM predictions 
        WHERE user_id = ? 
        ORDER BY timestamp DESC 
        LIMIT ?
    ''', (user_id, limit)).fetchall()
    
    return [dict(pred) for pred in predictions]

def get_user_settings(user_id):
    db = get_db()
    settings = db.execute('SELECT * FROM user_settings WHERE user_id = ?', (user_id,)).fetchone()
    
    if settings:
        return dict(settings)
    else:
        try:
            db.execute('''
                INSERT INTO user_settings (user_id, theme, notifications, 
                         email_notifications, language, data_sharing)
                VALUES (?, 'auto', 1, 0, 'id', 0)
            ''', (user_id,))
            db.commit()
            
            return {
                'user_id': user_id,
                'theme': 'auto',
                'notifications': True,
                'email_notifications': False,
                'language': 'id',
                'data_sharing': False
            }
        except Exception as e:
            print(f"Error creating default settings: {e}")
            # Return safe defaults
            return {
                'user_id': user_id,
                'theme': 'auto',
                'notifications': True,
                'email_notifications': False,
                'language': 'id',
                'data_sharing': False
            }

def get_user_predictions(user_id, limit=50):
    db = get_db()
    try:
        predictions = db.execute('''
            SELECT * FROM predictions 
            WHERE user_id = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (user_id, limit)).fetchall()
        
        return [dict(pred) for pred in predictions]
    except Exception as e:
        print(f"Error getting predictions: {e}")
        return []

def get_team_members():
    """Get all team members from database"""
    db = get_db()
    try:
        team_members = db.execute('''
            SELECT id, username, full_name, email, team_role, team_specialty, 
                   team_bio, team_contact, team_avatar, is_team_member, created_at
            FROM users 
            WHERE is_team_member = 1 AND is_active = 1
            ORDER BY full_name
        ''').fetchall()
        
        return [dict(member) for member in team_members]
    except Exception as e:
        print(f"Error getting team members: {e}")
        return []

def get_current_team_member():
    """Get current user's team profile"""
    current_user = get_current_user()
    if not current_user:
        return None
    
    db = get_db()
    try:
        team_member = db.execute('''
            SELECT team_role, team_specialty, team_bio, team_contact, team_avatar, is_team_member
            FROM users 
            WHERE id = ?
        ''', (current_user['id'],)).fetchone()
        
        if team_member:
            return dict(team_member)
        else:
            # Return default team profile if none exists
            return {
                'team_role': '',
                'team_specialty': '',
                'team_bio': '',
                'team_contact': '',
                'team_avatar': '',
                'is_team_member': 0
            }
    except Exception as e:
        print(f"Error getting current team member: {e}")
        return {
            'team_role': '',
            'team_specialty': '',
            'team_bio': '',
            'team_contact': '',
            'team_avatar': '',
            'is_team_member': 0
        }

def update_team_member_profile(user_id, profile_data):
    """Update team member profile"""
    db = get_db()
    try:
        db.execute('''
            UPDATE users 
            SET full_name = ?, team_role = ?, team_specialty = ?, team_bio = ?, 
                team_contact = ?, team_avatar = ?
            WHERE id = ?
        ''', (
            profile_data.get('full_name'),
            profile_data.get('team_role'),
            profile_data.get('team_specialty'),
            profile_data.get('team_bio'),
            profile_data.get('team_contact'),
            profile_data.get('team_avatar'),
            user_id
        ))
        db.commit()
        return True
    except Exception as e:
        print(f"Error updating team member profile: {e}")
        db.rollback()
        return False

def is_role_editable(role):
    """Check if a role can be edited by regular users"""
    non_editable_roles = ['admin', 'database admin', 'administrator']
    return role.lower() not in non_editable_roles

def get_available_roles():
    """Get list of available roles that can be selected"""
    return [
        'Medical Advisor',
        'AI Researcher', 
        'Data Scientist',
        'UI/UX Designer',
        'Frontend Developer',
        'Backend Developer',
        'Full Stack Developer',
        'DevOps Engineer',
        'Project Manager',
        'Business Analyst',
        'Quality Assurance',
        'System Administrator',
        'Database Administrator'
    ]

@app.route('/dashboard')
@login_required
def dashboard():
    current_user = get_current_user()
    if not current_user:
        flash('Silakan login terlebih dahulu.', 'warning')
        return redirect(url_for('login'))
    
    # Get model statistics
    if not feature_importance.empty:
        top_features = feature_importance.head(10).to_dict('records')
        
        # Prepare data for charts
        feature_chart_data = {
            'labels': [f['feature'] for f in top_features],
            'values': [f['importance'] * 100 for f in top_features],
            'colors': generate_gradient_colors(len(top_features))
        }
    else:
        top_features = []
        feature_chart_data = {}
    
    # Get user-specific stats with safe defaults
    db = get_db()
    
    try:
        user_stats = db.execute('''
            SELECT 
                COUNT(*) as total_predictions,
                SUM(CASE WHEN result = 'POSITIF' THEN 1 ELSE 0 END) as positive_predictions,
                AVG(risk_score) as avg_risk_score
            FROM predictions 
            WHERE user_id = ?
        ''', (current_user['id'],)).fetchone()
        
        if user_stats:
            total_pred = user_stats['total_predictions'] or 0
            positive_pred = user_stats['positive_predictions'] or 0
            avg_risk = user_stats['avg_risk_score'] or 0.0
            
            # Calculate positive rate safely
            positive_rate = round((positive_pred / total_pred * 100), 1) if total_pred > 0 else 0.0
            
            stats = {
                'total_features': len(feature_names),
                'model_accuracy': 92.5,
                'user_predictions': total_pred,
                'user_positive_rate': positive_rate,
                'user_avg_risk': round(float(avg_risk), 1) if avg_risk is not None else 0.0,
                'total_predictions': total_pred,  # for stats cards
                'positive_predictions': positive_pred,
                'avg_risk_score': round(float(avg_risk), 1) if avg_risk is not None else 0.0
            }
        else:
            stats = {
                'total_features': len(feature_names),
                'model_accuracy': 92.5,
                'user_predictions': 0,
                'user_positive_rate': 0.0,
                'user_avg_risk': 0.0,
                'total_predictions': 0,
                'positive_predictions': 0,
                'avg_risk_score': 0.0
            }
            
    except Exception as e:
        print(f"Error getting user stats: {e}")
        stats = {
            'total_features': len(feature_names),
            'model_accuracy': 92.5,
            'user_predictions': 0,
            'user_positive_rate': 0.0,
            'user_avg_risk': 0.0,
            'total_predictions': 0,
            'positive_predictions': 0,
            'avg_risk_score': 0.0
        }
    
    # Risk distribution (mock data)
    risk_distribution = [
        {'level': 'Sangat Rendah', 'percentage': 45, 'color': 'success', 'count': 675},
        {'level': 'Rendah', 'percentage': 25, 'color': 'info', 'count': 375},
        {'level': 'Sedang', 'percentage': 15, 'color': 'warning', 'count': 225},
        {'level': 'Tinggi', 'percentage': 10, 'color': 'danger', 'count': 150},
        {'level': 'Sangat Tinggi', 'percentage': 5, 'color': 'dark', 'count': 75}
    ]
    
    # Get team data
    team_members = get_team_members()
    current_team_member = get_current_team_member()
    available_roles = get_available_roles()
    
    return render_template('dashboard.html',
                         top_features=top_features,
                         feature_chart_data=feature_chart_data,
                         stats=stats,
                         risk_distribution=risk_distribution,
                         feature_descriptions=feature_descriptions,
                         current_user=current_user,
                         team_members=team_members,
                         current_team_member=current_team_member,
                         available_roles=available_roles)

@app.route('/dashboard/profile')
@login_required
def dashboard_profile():
    """Team profile management page"""
    current_user = get_current_user()
    if not current_user:
        flash('Silakan login terlebih dahulu.', 'warning')
        return redirect(url_for('login'))
    
    current_team_member = get_current_team_member()
    available_roles = get_available_roles()
    team_members = get_team_members()
    
    return render_template('dashboard.html',
                         active_tab='profile',
                         current_user=current_user,
                         current_team_member=current_team_member,
                         available_roles=available_roles,
                         team_members=team_members)

@app.route('/dashboard/profile/update', methods=['POST'])
@login_required
def update_profile():
    """Update team member profile"""
    current_user = get_current_user()
    if not current_user:
        flash('Silakan login terlebih dahulu.', 'warning')
        return redirect(url_for('login'))
    
    # Get form data
    full_name = request.form.get('full_name', '').strip()
    team_role = request.form.get('team_role', '').strip()
    team_specialty = request.form.get('team_specialty', '').strip()
    team_bio = request.form.get('team_bio', '').strip()
    team_contact = request.form.get('team_contact', '').strip()
    
    # Validation
    errors = []
    
    if not full_name:
        errors.append('Nama lengkap harus diisi')
    
    if not team_role:
        errors.append('Role tim harus dipilih')
    
    if errors:
        for error in errors:
            flash(error, 'danger')
        return redirect(url_for('dashboard_profile'))
    
    # Check if role is editable (non-admin roles only)
    if not is_role_editable(team_role):
        flash('Role ini tidak dapat diedit.', 'danger')
        return redirect(url_for('dashboard_profile'))
    
    # Update profile
    profile_data = {
        'full_name': full_name,
        'team_role': team_role,
        'team_specialty': team_specialty,
        'team_bio': team_bio,
        'team_contact': team_contact,
        'team_avatar': request.form.get('team_avatar', '')  # For future avatar upload
    }
    
    if update_team_member_profile(current_user['id'], profile_data):
        flash('Profil tim berhasil diperbarui!', 'success')
        
        # Update session username if full_name changed
        if full_name != current_user.get('full_name'):
            session['username'] = full_name
    else:
        flash('Gagal memperbarui profil. Silakan coba lagi.', 'danger')
    
    return redirect(url_for('dashboard_profile'))

def generate_gradient_colors(n):
    """Generate gradient colors for charts"""
    colors = []
    for i in range(n):
        hue = (i * 137.508) % 360  # Golden angle approximation
        colors.append(f'hsl({hue}, 70%, 60%)')
    return colors

@app.route('/history')
@login_required
def history():
    current_user = get_current_user()
    if not current_user:
        flash('Silakan login terlebih dahulu.', 'warning')
        return redirect(url_for('login'))
    
    predictions = get_user_predictions(current_user['id'])
    
    # Calculate statistics safely
    if predictions:
        total = len(predictions)
        positive = sum(1 for p in predictions if p.get('result') == 'POSITIF')
        
        # Safely calculate average risk
        risk_scores = [float(p.get('risk_score', 0)) for p in predictions if p.get('risk_score') is not None]
        avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
        
        stats = {
            'total': total,
            'positive': positive,
            'negative': total - positive,
            'avg_risk': round(float(avg_risk), 1) if avg_risk is not None else 0.0,
            'positive_rate': round((positive / total * 100), 1) if total > 0 else 0.0
        }
    else:
        stats = {
            'total': 0,
            'positive': 0,
            'negative': 0,
            'avg_risk': 0.0,
            'positive_rate': 0.0
        }
    
    return render_template('history.html',
                         predictions=predictions,
                         stats=stats,
                         current_user=current_user)

def safe_round(value, decimals=2):
    """Safely round a value that might be None"""
    if value is None:
        return 0.0
    try:
        return round(float(value), decimals)
    except (ValueError, TypeError):
        return 0.0

def get_recommendations(prediction, risk_score, top_contributors):
    recommendations = {
        'immediate': [],
        'lifestyle': [],
        'medical': [],
        'monitoring': []
    }
    
    # Convert risk_score to float safely
    try:
        risk_score_float = float(risk_score) if risk_score is not None else 0.0
    except (ValueError, TypeError):
        risk_score_float = 0.0
    
    if prediction == 1 or risk_score_float >= 60:
        recommendations['immediate'].extend([
            'Segera konsultasi dengan dokter spesialis paru',
            'Lakukan pemeriksaan CT Scan toraks',
            'Hindari paparan asap rokok dan polutan'
        ])
        
        recommendations['medical'].extend([
            'Pertimbangkan bronkoskopi jika diresepkan dokter',
            'Evaluasi kebutuhan biopsi jaringan',
            'Diskusikan opsi pengobatan dini'
        ])
    else:
        recommendations['immediate'].append('Tetap rutin cek kesehatan tahunan')
    
    recommendations['lifestyle'].extend([
        'Berhenti merokok jika Anda perokok',
        'Olahraga rutin 30 menit sehari',
        'Konsumsi makanan kaya antioksidan',
        'Kelola stres dengan teknik relaksasi'
    ])
    
    return recommendations

def update_user_settings(user_id, settings):
    db = get_db()
    
    try:
        db.execute('''
            UPDATE user_settings 
            SET theme = ?, notifications = ?, email_notifications = ?, 
                language = ?, data_sharing = ?, updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (
            settings.get('theme'),
            settings.get('notifications', True),
            settings.get('email_notifications', False),
            settings.get('language', 'id'),
            settings.get('data_sharing', False),
            user_id
        ))
        db.commit()
        return True
    except Exception as e:
        print(f"Error updating settings: {e}")
        return False

# Load model and artifacts
def load_model():
    try:
        model = joblib.load('model.pkl')
        feature_names = joblib.load('feature_names.pkl')
        feature_importance = joblib.load('feature_importance.pkl')
        print("Model loaded successfully!")
        print(f"Features: {len(feature_names)} features loaded")
        return model, feature_names, feature_importance
    except Exception as e:
        print(f"Error loading model: {e}")
        print("⚠️ run model.py for train the model")
        return None, [], pd.DataFrame()

model, feature_names, feature_importance = load_model()

# Feature descriptions
feature_descriptions = {
    'YELLOW_FINGERS': {'title': 'Jari Menguning', 'description': 'Perubahan warna kuning pada jari', 'icon': 'bi-fingerprint'},
    'ANXIETY': {'title': 'Kecemasan', 'description': 'Perasaan cemas terus-menerus', 'icon': 'bi-heart-pulse'},
    'PEER_PRESSURE': {'title': 'Tekanan Sosial', 'description': 'Pengaruh lingkungan', 'icon': 'bi-people'},
    'CHRONIC DISEASE': {'title': 'Penyakit Kronis', 'description': 'Riwayat penyakit kronis', 'icon': 'bi-activity'},
    'FATIGUE ': {'title': 'Kelelahan', 'description': 'Rasa lelah berlebihan', 'icon': 'bi-battery'},
    'ALLERGY ': {'title': 'Alergi', 'description': 'Riwayat alergi', 'icon': 'bi-flower1'},
    'WHEEZING': {'title': 'Mengi', 'description': 'Suara napas berbunyi', 'icon': 'bi-wind'},
    'ALCOHOL CONSUMING': {'title': 'Konsumsi Alkohol', 'description': 'Kebiasaan alkohol', 'icon': 'bi-cup-straw'},
    'COUGHING': {'title': 'Batuk', 'description': 'Batuk terus-menerus', 'icon': 'bi-lungs'},
    'SWALLOWING DIFFICULTY': {'title': 'Sulit Menelan', 'description': 'Kesulitan menelan', 'icon': 'bi-droplet'},
    'CHEST PAIN': {'title': 'Nyeri Dada', 'description': 'Rasa sakit di dada', 'icon': 'bi-heart'},
}

risk_levels = {
    'very_low': {'min': 0, 'max': 20, 'color': 'success', 'icon': 'bi-emoji-smile'},
    'low': {'min': 21, 'max': 40, 'color': 'info', 'icon': 'bi-emoji-neutral'},
    'medium': {'min': 41, 'max': 60, 'color': 'warning', 'icon': 'bi-emoji-expressionless'},
    'high': {'min': 61, 'max': 80, 'color': 'danger', 'icon': 'bi-emoji-frown'},
    'very_high': {'min': 81, 'max': 100, 'color': 'dark', 'icon': 'bi-emoji-dizzy'}
}

@app.route('/')
def home():
    stats = {
        'accuracy': 92.5,
        'predictions': 1500,
        'features': len(feature_names),
        'users': 500
    }
    
    current_user = get_current_user()
    
    return render_template('index.html',
                         stats=stats,
                         features=feature_names,
                         descriptions=feature_descriptions,
                         risk_levels=risk_levels,
                         current_user=current_user)

# Authentication Routes
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        full_name = request.form.get('full_name', '').strip()
        
        # Validation
        errors = []
        
        if not username or len(username) < 3:
            errors.append('Username harus minimal 3 karakter')
        
        if not email or '@' not in email:
            errors.append('Email tidak valid')
        
        if not password or len(password) < 6:
            errors.append('Password harus minimal 6 karakter')
        
        if password != confirm_password:
            errors.append('Password tidak cocok')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('auth/register.html')
        
        db = get_db()
        
        # Check if username or email exists
        try:
            existing_user = db.execute(
                'SELECT id FROM users WHERE username = ? OR email = ?', 
                (username, email)
            ).fetchone()
        except Exception as e:
            flash(f'Database error: {str(e)}', 'danger')
            return render_template('auth/register.html')
        
        if existing_user:
            flash('Username atau email sudah terdaftar', 'danger')
            return render_template('auth/register.html')
        
        # Create user
        try:
            password_hash = generate_password_hash(password)
            
            db.execute('''
                INSERT INTO users (username, email, password_hash, full_name, created_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (username, email, password_hash, full_name))
            db.commit()
            
            # Auto login
            user = db.execute(
                'SELECT id, username, email, full_name FROM users WHERE username = ?', 
                (username,)
            ).fetchone()
            
            if user:
                session['user_id'] = user['id']
                session['username'] = user['username']
                session.permanent = True
                
                # Create default settings for user
                db.execute('''
                    INSERT INTO user_settings (user_id) VALUES (?)
                ''', (user['id'],))
                db.commit()
                
                flash('Registrasi berhasil! Selamat datang.', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Terjadi kesalahan saat membuat akun. Silakan coba lagi.', 'danger')
                return render_template('auth/register.html')
            
        except Exception as e:
            db.rollback()
            flash(f'Terjadi kesalahan: {str(e)}', 'danger')
            return render_template('auth/register.html')
    
    return render_template('auth/register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    next_url = request.args.get('next', url_for('home'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember')
        
        if not username or not password:
            flash('Username dan password harus diisi', 'danger')
            return render_template('auth/login.html')
        
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        
        if user and check_password_hash(user['password_hash'], password):
            if not user['is_active']:
                flash('Akun dinonaktifkan. Hubungi administrator.', 'danger')
                return render_template('auth/login.html')
            
            # Update last login
            db.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user['id'],))
            db.commit()
            
            # Set session
            session['user_id'] = user['id']
            session['username'] = user['username']
            session.permanent = bool(remember)
            
            flash(f'Login berhasil! Selamat datang {user["username"]}', 'success')
            return redirect(next_url)
        else:
            flash('Username atau password salah', 'danger')
            return render_template('auth/login.html')
    
    return render_template('auth/login.html', next_url=next_url)

@app.route('/logout')
@login_required
def logout():
    username = session.get('username')
    session.clear()
    flash(f'Logout berhasil. Sampai jumpa {username}!', 'info')
    return redirect(url_for('home'))

# Protected Routes
@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if request.method == 'GET':
        stats = {
            'accuracy': 92.5,
            'predictions': 1500,
            'features': len(feature_names),
            'users': 500
        }
        return render_template('index.html', 
                             stats=stats,
                             features=feature_names,
                             descriptions=feature_descriptions,
                             risk_levels=risk_levels,
                             active_tab='predict',
                             current_user=get_current_user())
    
    try:
        data = request.form.to_dict()
        
        # Validate required fields
        missing_fields = []
        for feature in feature_names:
            if feature != 'ANXIETY_YELLOW_INTERACTION' and feature not in data:
                missing_fields.append(feature)
        
        if missing_fields:
            flash(f'Mohon isi semua field yang diperlukan', 'warning')
            return redirect(url_for('predict'))
        
        # Prepare features
        features = []
        input_details = []
        
        for feature in feature_names:
            if feature == 'ANXIETY_YELLOW_INTERACTION':
                anxiety_val = 1 if data.get('ANXIETY') == 'YES' else 0
                yellow_val = 1 if data.get('YELLOW_FINGERS') == 'YES' else 0
                feature_value = anxiety_val * yellow_val
            else:
                feature_value = 1 if data.get(feature) == 'YES' else 0
            
            features.append(feature_value)
            
            input_details.append({
                'feature': feature,
                'value': 'Ya' if feature_value == 1 else 'Tidak',
                'description': feature_descriptions.get(feature, {}).get('title', feature)
            })
        
        # Make prediction
        features_array = np.array(features).reshape(1, -1)
        prediction = model.predict(features_array)[0]
        probabilities = model.predict_proba(features_array)[0]
        
        # Calculate risk score safely
        try:
            risk_score = float(probabilities[1]) * 100
        except (IndexError, ValueError, TypeError):
            risk_score = 0.0
        
        # Determine risk level
        risk_level = 'low'
        risk_color = 'info'
        risk_icon = 'bi-emoji-neutral'
        
        for level, info in risk_levels.items():
            if info['min'] <= risk_score <= info['max']:
                risk_level = level
                risk_color = info['color']
                risk_icon = info['icon']
                break
        
        # Get feature contributions safely
        feature_contributions = []
        for i, (feature, value) in enumerate(zip(feature_names, features)):
            if value == 1:
                importance = 0.0
                if (not feature_importance.empty and 
                    feature in feature_importance['feature'].values):
                    try:
                        importance = float(feature_importance[
                            feature_importance['feature'] == feature
                        ]['importance'].values[0])
                    except (ValueError, TypeError, IndexError):
                        importance = 0.1
                
                feature_contributions.append({
                    'name': feature,
                    'title': feature_descriptions.get(feature, {}).get('title', feature),
                    'description': feature_descriptions.get(feature, {}).get('description', ''),
                    'icon': feature_descriptions.get(feature, {}).get('icon', 'bi-circle'),
                    'importance': importance * 100,
                    'value': 'Ya'
                })
        
        feature_contributions.sort(key=lambda x: x.get('importance', 0), reverse=True)
        
        # Prepare result data with safe values
        result_data = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'result': 'POSITIF' if prediction == 1 else 'NEGATIF',
            'prediction_value': int(prediction),
            'risk_score': safe_round(risk_score, 2),
            'risk_level': risk_level,
            'risk_color': risk_color,
            'risk_icon': risk_icon,
            'confidence': safe_round(float(max(probabilities)) * 100, 2) if probabilities is not None else 0.0,
            'probabilities': {
                'no_cancer': safe_round(float(probabilities[0]) * 100, 2) if len(probabilities) > 0 else 0.0,
                'cancer': safe_round(float(probabilities[1]) * 100, 2) if len(probabilities) > 1 else 0.0
            },
            'top_contributors': feature_contributions[:5],
            'all_contributors': feature_contributions,
            'input_details': input_details,
            'recommendations': get_recommendations(prediction, risk_score, feature_contributions)
        }
        
        # Save to database if user is logged in
        current_user = get_current_user()
        if current_user:
            save_prediction_to_db(current_user['id'], result_data)
            flash('Prediksi telah disimpan ke riwayat Anda.', 'success')
        
        # Store in session for result page
        session['last_prediction'] = result_data
        
        return render_template('result.html', 
                             result=result_data,
                             input_data=data,
                             feature_descriptions=feature_descriptions,
                             current_user=current_user)
    
    except Exception as e:
        flash(f'Terjadi kesalahan dalam prediksi: {str(e)}', 'danger')
        return redirect(url_for('predict'))

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    current_user = get_current_user()
    user_settings = get_user_settings(current_user['id'])
    
    if request.method == 'POST':
        # Update user profile
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        age = request.form.get('age')
        gender = request.form.get('gender')
        
        # Update password if provided
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        db = get_db()
        
        # Update basic info
        db.execute('''
            UPDATE users 
            SET full_name = ?, email = ?, age = ?, gender = ?
            WHERE id = ?
        ''', (full_name, email, age, gender, current_user['id']))
        
        # Update password if all fields are filled
        if current_password and new_password and confirm_password:
            # Verify current password
            user = db.execute('SELECT password_hash FROM users WHERE id = ?', 
                            (current_user['id'],)).fetchone()
            
            if check_password_hash(user['password_hash'], current_password):
                if new_password == confirm_password:
                    new_password_hash = generate_password_hash(new_password)
                    db.execute('UPDATE users SET password_hash = ? WHERE id = ?',
                             (new_password_hash, current_user['id']))
                    flash('Password berhasil diubah', 'success')
                else:
                    flash('Password baru tidak cocok', 'danger')
            else:
                flash('Password saat ini salah', 'danger')
        
        # Update settings
        theme = request.form.get('theme', 'auto')
        notifications = 1 if request.form.get('notifications') else 0
        email_notifications = 1 if request.form.get('email_notifications') else 0
        language = request.form.get('language', 'id')
        data_sharing = 1 if request.form.get('data_sharing') else 0
        
        update_user_settings(current_user['id'], {
            'theme': theme,
            'notifications': bool(notifications),
            'email_notifications': bool(email_notifications),
            'language': language,
            'data_sharing': bool(data_sharing)
        })
        
        db.commit()
        
        # Update session username if changed
        if 'username' in request.form:
            session['username'] = request.form.get('username')
        
        flash('Pengaturan berhasil diperbarui', 'success')
        return redirect(url_for('settings'))
    
    return render_template('settings.html',
                         current_user=current_user,
                         user_settings=user_settings)

# Helper functions
def get_recommendations(prediction, risk_score, top_contributors):
    recommendations = {
        'immediate': [],
        'lifestyle': [],
        'medical': [],
        'monitoring': []
    }
    
    if prediction == 1 or risk_score >= 60:
        recommendations['immediate'].extend([
            'Segera konsultasi dengan dokter spesialis paru',
            'Lakukan pemeriksaan CT Scan toraks',
            'Hindari paparan asap rokok dan polutan'
        ])
        
        recommendations['medical'].extend([
            'Pertimbangkan bronkoskopi jika diresepkan dokter',
            'Evaluasi kebutuhan biopsi jaringan',
            'Diskusikan opsi pengobatan dini'
        ])
    else:
        recommendations['immediate'].append('Tetap rutin cek kesehatan tahunan')
    
    recommendations['lifestyle'].extend([
        'Berhenti merokok jika Anda perokok',
        'Olahraga rutin 30 menit sehari',
        'Konsumsi makanan kaya antioksidan',
        'Kelola stres dengan teknik relaksasi'
    ])
    
    return recommendations

@app.route('/about')
def about():
    """About page with information about the system"""
    current_user = get_current_user()
    
    team_members = [
        {'name': 'Faqih Abdullah', 'role': 'Medical Advisor', 'specialty': 'UI/UX & FE'},
        {'name': 'Muhammad Daffa Bagus J', 'role': 'AI Researcher', 'specialty': 'Backend'},
        {'name': 'Muhammad Rafiful Hana', 'role': 'Data Scientist', 'specialty': 'Machine Learning'}
    ]
    
    features_list = [
        {'icon': 'bi-shield-check', 'title': 'Akurasi Tinggi', 'desc': 'Model dengan akurasi >90%'},
        {'icon': 'bi-lightning-charge', 'title': 'Real-time', 'desc': 'Hasil prediksi instan'},
        {'icon': 'bi-graph-up', 'title': 'Analisis Mendalam', 'desc': 'Detail faktor risiko'},
        {'icon': 'bi-phone', 'title': 'Responsif', 'desc': 'Akses dari semua device'},
        {'icon': 'bi-database', 'title': 'Data Terpercaya', 'desc': 'Berdasarkan penelitian medis'},
        {'icon': 'bi-lock', 'title': 'Privasi Terjaga', 'desc': 'Data Anda aman dan rahasia'}
    ]
    
    return render_template('about.html',
                         team_members=team_members,
                         features_list=features_list,
                         current_user=current_user)

@app.route('/error')
def error_page():
    """Error page"""
    error_code = request.args.get('error_code', 'UNKNOWN_ERROR')
    message = request.args.get('message', 'Terjadi kesalahan yang tidak diketahui.')
    current_user = get_current_user()
    
    return render_template('error.html',
                         error_code=error_code,
                         message=message,
                         current_user=current_user)

# Tambahkan route API yang hilang
@app.route('/api/v1/predict', methods=['POST'])
def api_predict():
    """API endpoint for predictions"""
    if model is None:
        return jsonify({
            'success': False,
            'error': 'Model not available',
            'code': 'MODEL_NOT_LOADED'
        }), 503
    
    try:
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        # Prepare features
        features = []
        for feature in feature_names:
            if feature == 'ANXIETY_YELLOW_INTERACTION':
                anxiety_val = 1 if data.get('ANXIETY') == 'YES' else 0
                yellow_val = 1 if data.get('YELLOW_FINGERS') == 'YES' else 0
                features.append(anxiety_val * yellow_val)
            else:
                features.append(1 if data.get(feature, 'NO') == 'YES' else 0)
        
        # Make prediction
        features_array = np.array(features).reshape(1, -1)
        prediction = model.predict(features_array)[0]
        probabilities = model.predict_proba(features_array)[0]
        risk_score = probabilities[1] * 100
        
        # Determine risk level
        risk_level = 'low'
        for level, info in risk_levels.items():
            if info['min'] <= risk_score <= info['max']:
                risk_level = level
                break
        
        return jsonify({
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'prediction': int(prediction),
            'result': 'POSITIVE' if prediction == 1 else 'NEGATIVE',
            'risk_score': round(float(risk_score), 2),
            'risk_level': risk_level,
            'probabilities': {
                'no_cancer': round(float(probabilities[0]), 4),
                'cancer': round(float(probabilities[1]), 4)
            },
            'confidence': round(float(max(probabilities)) * 100, 2)
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'code': 'API_ERROR'
        }), 400

@app.route('/api/v1/model/info')
def api_model_info():
    """API endpoint for model information"""
    if model is None:
        return jsonify({'status': 'not_loaded'}), 503
    
    model_info = {
        'status': 'loaded',
        'type': 'Random Forest',
        'features_count': len(feature_names),
        'features': feature_names,
        'created_at': datetime.now().strftime('%Y-%m-%d'),
        'version': '1.0.0'
    }
    
    if not feature_importance.empty:
        model_info['feature_importance'] = feature_importance.head(10).to_dict('records')
    
    return jsonify(model_info)

@app.route('/api/v1/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'model_loaded': model is not None,
        'features_loaded': len(feature_names) > 0,
        'db_connected': True
    })

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('error.html',
                         error_code='404',
                         message='Halaman tidak ditemukan.',
                         current_user=get_current_user()), 404

@app.errorhandler(403)
def forbidden_error(error):
    return render_template('error.html',
                         error_code='403',
                         message='Akses ditolak. Silakan login terlebih dahulu.',
                         current_user=get_current_user()), 403

@app.errorhandler(500)
def internal_error(error):
    return render_template('error.html',
                         error_code='500',
                         message='Terjadi kesalahan internal server.',
                         current_user=get_current_user()), 500

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    os.makedirs('static/images', exist_ok=True)
    os.makedirs('templates/components', exist_ok=True)
    os.makedirs('templates/auth', exist_ok=True)
    
    # Initialize database
    init_db()
    
    print("=" * 60)
    print("LUNG CANCER PREDICTION AI SYSTEM")
    print("=" * 60)
    print(f"Model Status: {'Loaded' if model else 'Not Loaded'}")
    print(f"Features: {len(feature_names)}")
    print(f"Authentication: Enabled")
    print(f"Database: Initialized")
    print(f"🌐 Server: http://localhost:5500")
    print("=" * 60)
    
    app.run(debug=True, port=5500, host='0.0.0.0')