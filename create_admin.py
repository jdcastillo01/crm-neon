from werkzeug.security import generate_password_hash
from app import app
from models import db, User

with app.app_context():
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", password=generate_password_hash("admin"), role="admin")
        db.session.add(admin)
        db.session.commit()
        print("Usuario admin creado: admin / admin")
    else:
        print("Usuario admin ya existe.")
