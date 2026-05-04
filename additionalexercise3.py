import os
from flask import Flask, render_template, request, redirect, url_for, flash, current_app
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, current_user
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max file size

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# User database model
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    display_name = db.Column(db.String(150), default="New User")
    image_filename = db.Column(db.String(250), nullable=True)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Temporary route to create a dummy user for testing
@app.route('/create-user')
def create_user():
    if not User.query.filter_by(username='ruiel').first():
        user = User(username='ruiel', display_name='Ruiel')
        db.session.add(user)
        db.session.commit()
    return 'User created! <a href="/login">Log In</a>'

# Login route to authenticate the user for testing
@app.route('/login')
def login():
    user = User.query.filter_by(username='ruiel').first()
    if user:
        login_user(user)
        flash('Logged in as Ruiel!', 'success')
        return redirect(url_for('dashboard'))
    return 'No user found. Visit /create-user first.'

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = User.query.get(current_user.id)
    if not user or user.id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        # Update display name
        display_name = request.form.get('display_name')
        if display_name:
            user.display_name = display_name

        # Handle profile picture
        if 'profile_picture' in request.files:
            file = request.files['profile_picture']
            if file and file.filename != '':
                if allowed_file(file.filename) and file.mimetype.startswith('image/'):
                    filename = secure_filename(file.filename)
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    user.image_filename = filename
                else:
                    flash('Invalid file format. Use .jpg, .jpeg, or .png.', 'danger')
                    return redirect(url_for('profile'))

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('profile.html', user=current_user)

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user)

# Create database tables before running the app
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)