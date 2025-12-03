import csv
from io import StringIO
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, make_response
from werkzeug.security import check_password_hash, generate_password_hash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from config import Config
from models import db, User, Cliente

app = Flask(__name__)
app.config.from_object(Config)

# inicializar extensiones
db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# crear la base de datos si no existe
with app.app_context():
    db.create_all()

@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("dashboard"))
        else:
            flash("Usuario o contraseña incorrectos", "error")
    return render_template("login.html")

@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        clientes = Cliente.query.order_by(Cliente.id.desc()).all()
    else:
        clientes = Cliente.query.filter_by(user_id=current_user.id).order_by(Cliente.id.desc()).all()
    return render_template("dashboard.html", clientes=clientes)

@app.route("/cliente/json/<int:id>")
@login_required
def cliente_json(id):
    cliente = Cliente.query.get_or_404(id)
    if current_user.role != "admin" and cliente.user_id != current_user.id:
        return jsonify({"error":"Permisos insuficientes"}), 403
    return jsonify({
        "id": cliente.id,
        "nombre": cliente.nombre,
        "correo": cliente.correo,
        "telefono": cliente.telefono or ""
    })

# --- CREATE cliente (POST) ---
@app.route("/add_cliente", methods=["POST"])
@login_required
def add_cliente():
    nombre = request.form.get("nombre", "").strip()
    correo = request.form.get("correo", "").strip().lower()
    telefono = request.form.get("telefono", "").strip()

    # Validaciones básicas
    if not nombre or not correo:
        flash("Nombre y correo son obligatorios", "error")
        return redirect(url_for("dashboard"))

    # Unicidad: correo y telefono (si viene) - globalmente
    existing_email = Cliente.query.filter(Cliente.correo == correo).first()
    if existing_email:
        flash("Ya existe un cliente con ese correo electrónico.", "error")
        return redirect(url_for("dashboard"))

    if telefono:
        existing_phone = Cliente.query.filter(Cliente.telefono == telefono).first()
        if existing_phone:
            flash("Ya existe un cliente con ese número de teléfono.", "error")
            return redirect(url_for("dashboard"))

    nuevo = Cliente(nombre=nombre, correo=correo, telefono=telefono, user_id=current_user.id)
    db.session.add(nuevo)
    db.session.commit()
    flash("Cliente agregado correctamente", "success")
    return redirect(url_for("dashboard"))

# --- EDIT cliente: show form (GET) & update (POST) ---
@app.route("/edit_cliente/<int:id>", methods=["GET", "POST"])
@login_required
def edit_cliente(id):
    cliente = Cliente.query.get_or_404(id)
    # permisos
    if current_user.role != "admin" and cliente.user_id != current_user.id:
        flash("Permisos insuficientes", "error")
        return redirect(url_for("dashboard"))

    if request.method == "GET":
        # renderizamos la página de edición (si quieres modal, el JS puede usar /cliente/json/<id>)
        return render_template("edit_cliente.html", cliente=cliente)

    # POST: actualizar
    nombre = request.form.get("nombre", "").strip()
    correo = request.form.get("correo", "").strip().lower()
    telefono = request.form.get("telefono", "").strip()

    if not nombre or not correo:
        flash("Nombre y correo son obligatorios", "error")
        return redirect(url_for("edit_cliente", id=id))

    # Verificar unicidad (permitir el mismo email/phone si pertenece a este mismo cliente)
    existing_email = Cliente.query.filter(Cliente.correo == correo, Cliente.id != id).first()
    if existing_email:
        flash("Otro cliente ya usa ese correo electrónico.", "error")
        return redirect(url_for("edit_cliente", id=id))

    if telefono:
        existing_phone = Cliente.query.filter(Cliente.telefono == telefono, Cliente.id != id).first()
        if existing_phone:
            flash("Otro cliente ya usa ese número de teléfono.", "error")
            return redirect(url_for("edit_cliente", id=id))

    cliente.nombre = nombre
    cliente.correo = correo
    cliente.telefono = telefono
    db.session.commit()
    flash("Cliente actualizado correctamente", "success")
    return redirect(url_for("dashboard"))

# --- DELETE cliente (soporta POST from form o AJAX fetch) ---
@app.route("/delete_cliente/<int:id>", methods=["POST"])
@login_required
def delete_cliente(id):
    cliente = Cliente.query.get_or_404(id)
    if current_user.role != "admin" and cliente.user_id != current_user.id:
        # si es ajax, devolver JSON
        if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({"error":"Permisos insuficientes"}), 403
        flash("Permisos insuficientes", "error")
        return redirect(url_for("dashboard"))

    db.session.delete(cliente)
    db.session.commit()

    # Si es petición AJAX/Fetch => devolver JSON
    if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({"ok": True})
    # si fue formulario tradicional, redireccionar
    flash("Cliente eliminado correctamente", "success")
    return redirect(url_for("dashboard"))

# --- Export CSV (solo admin) ---
@app.route("/export_csv")
@login_required
def export_csv():
    if current_user.role != "admin":
        flash("No tienes permisos para exportar", "error")
        return redirect(url_for("dashboard"))

    clientes = Cliente.query.order_by(Cliente.id.asc()).all()

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Nombre", "Correo", "Teléfono", "Usuario"])

    for c in clientes:
        owner = c.owner.username if c.owner else ""
        writer.writerow([c.id, c.nombre, c.correo, c.telefono or "", owner])

    output.seek(0)
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = "attachment; filename=clientes.csv"
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    return response

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

# endpoint para registrar usuarios (solo admin puede crear otros admins)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':

        correo = request.form['correo']
        telefono = request.form['telefono']

        # Verificar duplicados
        existing_user_email = User.query.filter_by(correo=correo).first()
        existing_user_phone = User.query.filter_by(telefono=telefono).first()

        if existing_user_email:
            flash("Ya existe un usuario con ese correo electrónico", "error")
            return redirect(url_for('register'))

        if existing_user_phone:
            flash("Ya existe un usuario con ese número telefónico", "error")
            return redirect(url_for('register'))

        new_user = User(
            nombre=request.form['nombre'],
            correo=correo,
            telefono=telefono,
            password=generate_password_hash(request.form['password'])
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Usuario creado con éxito", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


if __name__ == "__main__":
    app.run(debug=True)
