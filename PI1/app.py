
import os
import re
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_mysqldb import MySQL

app = Flask(__name__)

# Configuración de la conexión a la base de datos 'Proyecto'
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'Proyecto'
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.secret_key = 'mysecretkey'

# Configuración para subida de fotos de perfil
UPLOAD_FOLDER = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 3 * 1024 * 1024  # Máximo 3 MB
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

mysql = MySQL(app)

# ==========================================
# FUNCIONES DE VALIDACIÓN EN BACKEND
# ==========================================

REGEX_LETRAS = re.compile(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$")
REGEX_NOMBRE_DOCTOR = re.compile(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ.\s]+$")
REGEX_CORREO = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
REGEX_TELEFONO = re.compile(r"^[0-9]{10}$")

def es_solo_letras(texto, min_len=2, max_len=60):
    texto = (texto or "").strip()
    return min_len <= len(texto) <= max_len and bool(REGEX_LETRAS.match(texto))

def es_correo_valido(correo):
    correo = (correo or "").strip()
    return len(correo) <= 60 and bool(REGEX_CORREO.match(correo))

def es_contacto_paciente_valido(contacto):
    contacto = (contacto or "").strip()
    return es_correo_valido(contacto) or bool(REGEX_TELEFONO.match(contacto))

def extension_permitida(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ==========================================
# RUTAS DE ACCESO (INICIO, LOGIN, REGISTRO)
# ==========================================

@app.route("/")
def inicio():
    return render_template("inicio.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form.get("correo", "").strip()
        password = request.form.get("password", "")

        if not es_correo_valido(correo) or len(password) < 6:
            flash("Ingresa un correo válido y una contraseña de al menos 6 caracteres.", "error")
            return render_template("login.html")

        cursor = mysql.connection.cursor()
        sql = """
            SELECT 
                usuarios.id,
                usuarios.nombre,
                usuarios.apellido_p,
                usuarios.apellido_m,
                usuarios.correo,
                usuarios.password,
                roles.nombre,
                usuarios.especialidad
            FROM usuarios 
            INNER JOIN roles ON usuarios.id_rol = roles.id_rol 
            WHERE usuarios.correo = %s
        """
        cursor.execute(sql, (correo,))
        usuario = cursor.fetchone()
        cursor.close()

        if usuario and check_password_hash(usuario[5], password):
            session["id_usuario"] = usuario[0]
            session["nombre"] = f"{usuario[1]} {usuario[2]}"
            session["correo"] = usuario[4]
            session["rol"] = usuario[6]
            session["especialidad"] = usuario[7] or "Psicología Clínica"

            flash("¡Bienvenido de nuevo!", "success")
            return redirect(url_for("home"))

        flash("Correo o contraseña incorrectos", "error")
        return render_template("login.html")

    return render_template("login.html")


@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        apellido_p = request.form.get("apellido_p", "").strip()
        apellido_m = request.form.get("apellido_m", "").strip()
        correo = request.form.get("correo", "").strip()
        password = request.form.get("password", "")
        id_rol = request.form.get("id_rol", "2")

        # Validaciones estrictas
        if not es_solo_letras(nombre, 2, 40) or not es_solo_letras(apellido_p, 2, 40) or not es_solo_letras(apellido_m, 2, 40):
            flash("Nombre y apellidos deben contener solo letras (mínimo 2 caracteres).", "error")
            return render_template("registro.html")

        if not es_correo_valido(correo):
            flash("Ingresa un correo electrónico válido.", "error")
            return render_template("registro.html")

        if len(password) < 8 or " " in password:
            flash("La contraseña debe tener al menos 8 caracteres y no contener espacios.", "error")
            return render_template("registro.html")

        if str(id_rol) not in ("1", "2"):
            id_rol = "2"

        password_hash = generate_password_hash(password)
        cursor = mysql.connection.cursor()

        cursor.execute("SELECT id FROM usuarios WHERE correo = %s", (correo,))
        if cursor.fetchone():
            cursor.close()
            flash("Este correo ya está registrado", "error")
            return render_template("registro.html")

        cursor.execute("""
            INSERT INTO usuarios (nombre, apellido_p, apellido_m, correo, password, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (nombre, apellido_p, apellido_m, correo, password_hash, int(id_rol)))

        mysql.connection.commit()
        cursor.close()

        flash("Registro exitoso. Ahora puedes iniciar sesión.", "success")
        return redirect(url_for("login"))

    return render_template("registro.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("inicio"))


# ==========================================
# VISTAS PRINCIPALES DEL SISTEMA PSICOLÓGICO
# ==========================================

@app.route("/home")
def home():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT COUNT(*) FROM pacientes")
    total_pacientes = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM citas WHERE fecha = CURDATE()")
    citas_hoy = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM consultas")
    consultas_realizadas = cursor.fetchone()[0]

    cursor.execute("""
        SELECT c.id, p.nombre, c.hora, c.estado 
        FROM citas c 
        INNER JOIN pacientes p ON c.id_paciente = p.id 
        WHERE c.fecha >= CURDATE()
        ORDER BY c.fecha ASC, c.hora ASC LIMIT 5
    """)
    proximas_citas = cursor.fetchall()
    cursor.close()

    return render_template(
        "home.html",
        active_page="home",
        total_pacientes=total_pacientes,
        citas_hoy=citas_hoy,
        consultas_realizadas=consultas_realizadas,
        proximas_citas=proximas_citas
    )


@app.route("/confirmar_cita/<int:id_cita>", methods=["POST"])
def confirmar_cita(id_cita):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()
    cursor.execute("UPDATE citas SET estado = 'Confirmado' WHERE id = %s", (id_cita,))
    mysql.connection.commit()
    cursor.close()

    flash("La cita ha sido confirmada correctamente", "success")
    return redirect(request.referrer or url_for("home"))


# --- MÓDULO DE PACIENTES ---
@app.route("/pacientes")
def pacientes():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    busqueda = request.args.get("q", "").strip()
    cursor = mysql.connection.cursor()
    if busqueda:
        cursor.execute("""
            SELECT id, nombre, edad, correo 
            FROM pacientes 
            WHERE nombre LIKE %s OR correo LIKE %s
            ORDER BY id DESC
        """, (f"%{busqueda}%", f"%{busqueda}%"))
    else:
        cursor.execute("SELECT id, nombre, edad, correo FROM pacientes ORDER BY id DESC")
    lista_pacientes = cursor.fetchall()
    cursor.close()

    return render_template("pacientes.html", active_page="pacientes", pacientes=lista_pacientes, busqueda=busqueda)


@app.route("/pacientes/agregar", methods=["POST"])
def agregar_paciente():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    nombre = request.form.get("nombre", "").strip()
    edad_raw = request.form.get("edad", "").strip()
    correo = request.form.get("correo", "").strip()

    # Validaciones estrictas
    if not es_solo_letras(nombre, 3, 60):
        flash("El nombre del paciente debe contener solo letras (mínimo 3).", "error")
        return redirect(url_for("pacientes"))

    if not edad_raw.isdigit() or not (1 <= int(edad_raw) <= 110):
        flash("La edad debe ser un número válido entre 1 y 110 años.", "error")
        return redirect(url_for("pacientes"))

    if not es_contacto_paciente_valido(correo):
        flash("Ingresa un correo electrónico válido o un teléfono de 10 dígitos.", "error")
        return redirect(url_for("pacientes"))

    cursor = mysql.connection.cursor()
    cursor.execute("INSERT INTO pacientes (nombre, edad, correo) VALUES (%s, %s, %s)", (nombre, int(edad_raw), correo))
    mysql.connection.commit()
    cursor.close()

    flash("Se agregó correctamente al paciente", "success")
    return redirect(url_for("pacientes"))


@app.route("/pacientes/editar/<int:id>", methods=["POST"])
def editar_paciente(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    nombre = request.form.get("nombre", "").strip()
    edad_raw = request.form.get("edad", "").strip()
    correo = request.form.get("correo", "").strip()

    if not es_solo_letras(nombre, 3, 60):
        flash("El nombre del paciente debe contener solo letras (mínimo 3).", "error")
        return redirect(url_for("pacientes"))

    if not edad_raw.isdigit() or not (1 <= int(edad_raw) <= 110):
        flash("La edad debe ser un número válido entre 1 y 110 años.", "error")
        return redirect(url_for("pacientes"))

    if not es_contacto_paciente_valido(correo):
        flash("Ingresa un correo electrónico válido o un teléfono de 10 dígitos.", "error")
        return redirect(url_for("pacientes"))

    cursor = mysql.connection.cursor()
    cursor.execute("UPDATE pacientes SET nombre=%s, edad=%s, correo=%s WHERE id=%s", (nombre, int(edad_raw), correo, id))
    mysql.connection.commit()
    cursor.close()

    flash("Se editó correctamente al paciente", "success")
    return redirect(url_for("pacientes"))


@app.route("/pacientes/eliminar/<int:id>", methods=["POST"])
def eliminar_paciente(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()
    try:
        # Eliminar primero registros asociados si no hay ON DELETE CASCADE
        cursor.execute("DELETE FROM citas WHERE id_paciente = %s", (id,))
        cursor.execute("DELETE FROM consultas WHERE id_paciente = %s", (id,))
        cursor.execute("DELETE FROM pacientes WHERE id = %s", (id,))
        mysql.connection.commit()
        flash("Se eliminó correctamente al paciente", "success")
    except Exception:
        mysql.connection.rollback()
        flash("No se pudo eliminar el paciente porque tiene registros activos.", "error")
    finally:
        cursor.close()

    return redirect(url_for("pacientes"))


# --- MÓDULO DE CITAS ---
@app.route("/citas")
def citas():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT c.id, p.nombre, c.fecha, c.hora, c.estado 
        FROM citas c 
        INNER JOIN pacientes p ON c.id_paciente = p.id 
        ORDER BY c.fecha ASC, c.hora ASC
    """)
    lista_citas = cursor.fetchall()
    cursor.execute("SELECT id, nombre FROM pacientes ORDER BY nombre ASC")
    lista_pacientes = cursor.fetchall()
    cursor.close()

    return render_template("citas.html", active_page="citas", citas=lista_citas, pacientes=lista_pacientes)


@app.route("/citas/agregar", methods=["POST"])
def agregar_cita():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    id_paciente = request.form.get("id_paciente", "").strip()
    fecha_str = request.form.get("fecha", "").strip()
    hora_str = request.form.get("hora", "").strip()

    # Validar paciente
    if not id_paciente.isdigit():
        flash("Selecciona un paciente válido.", "error")
        return redirect(url_for("citas"))

    # Validar formato de fecha y hora, y que no sean anteriores a hoy
    try:
        fecha_cita = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        hora_cita = datetime.strptime(hora_str[:5], "%H:%M").time()
    except ValueError:
        flash("Formato de fecha u hora inválido.", "error")
        return redirect(url_for("citas"))

    hoy = date.today()
    if fecha_cita < hoy:
        flash("No puedes agendar citas en fechas pasadas.", "error")
        return redirect(url_for("citas"))

    if not (datetime.strptime("08:00", "%H:%M").time() <= hora_cita <= datetime.strptime("20:00", "%H:%M").time()):
        flash("El horario de atención es de 08:00 a 20:00 hrs.", "error")
        return redirect(url_for("citas"))

    if fecha_cita == hoy and hora_cita <= datetime.now().time():
        flash("La hora seleccionada para hoy ya pasó.", "error")
        return redirect(url_for("citas"))

    cursor = mysql.connection.cursor()

    # Evitar citas duplicadas exactamente a la misma fecha y hora
    cursor.execute("SELECT id FROM citas WHERE fecha = %s AND hora = %s", (fecha_str, hora_str))
    if cursor.fetchone():
        cursor.close()
        flash("Ya existe una cita agendada en esa fecha y hora.", "error")
        return redirect(url_for("citas"))

    cursor.execute("""
        INSERT INTO citas (id_paciente, fecha, hora, estado) 
        VALUES (%s, %s, %s, 'Pendiente')
    """, (int(id_paciente), fecha_str, hora_str))
    mysql.connection.commit()
    cursor.close()

    flash("Se agendó correctamente la cita", "success")
    return redirect(url_for("citas"))


# --- MÓDULO DE CONSULTA PSICOLÓGICA ---
@app.route("/consulta", methods=["GET", "POST"])
def consulta():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    if request.method == "POST":
        tipo = request.form.get("tipo_registro", "nota").strip()
        contenido = request.form.get("contenido", "").strip()
        estado_emocional = request.form.get("estado_emocional", "Feliz").strip()
        id_paciente = request.form.get("id_paciente", "").strip()

        if tipo not in ("nota", "evaluacion"):
            tipo = "nota"

        if estado_emocional not in ("Triste", "Ansioso", "Feliz", "Estresado", "Otro"):
            estado_emocional = "Feliz"

        if not id_paciente.isdigit():
            cursor.close()
            flash("Paciente inválido.", "error")
            return redirect(url_for("consulta"))

        if len(contenido) < 10:
            cursor.close()
            flash("El texto debe contener al menos 10 caracteres válidos.", "error")
            return redirect(url_for("consulta", paciente_id=id_paciente))

        cursor.execute("""
            INSERT INTO consultas (id_paciente, fecha, tipo, contenido, estado_emocional)
            VALUES (%s, CURDATE(), %s, %s, %s)
        """, (int(id_paciente), tipo, contenido, estado_emocional))
        mysql.connection.commit()
        cursor.close()

        flash("Se guardó correctamente", "success")
        return redirect(url_for("consulta", paciente_id=id_paciente))

    cursor.execute("SELECT id, nombre, edad FROM pacientes ORDER BY nombre ASC")
    lista_pacientes = cursor.fetchall()

    paciente_id = request.args.get("paciente_id", type=int)
    if not paciente_id and lista_pacientes:
        paciente_id = lista_pacientes[0][0]

    paciente_actual = None
    historial = []
    if paciente_id:
        cursor.execute("SELECT id, nombre, edad FROM pacientes WHERE id = %s", (paciente_id,))
        paciente_actual = cursor.fetchone()
        cursor.execute("""
            SELECT DATE_FORMAT(fecha, '%%d/%%m/%%Y'), tipo, contenido, estado_emocional 
            FROM consultas 
            WHERE id_paciente = %s 
            ORDER BY id DESC
        """, (paciente_id,))
        historial = cursor.fetchall()

    cursor.close()
    return render_template(
        "consulta.html",
        active_page="consulta",
        pacientes=lista_pacientes,
        paciente_actual=paciente_actual,
        historial=historial
    )


# --- MÓDULO DE PERFIL ---
@app.route("/perfil", methods=["GET", "POST"])
def perfil():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        accion = request.form.get("accion")

        if accion == "foto":
            archivo = request.files.get("foto")
            if not archivo or archivo.filename == "":
                flash("Selecciona una imagen válida.", "error")
                return redirect(url_for("perfil"))

            if not extension_permitida(archivo.filename):
                flash("Formato no permitido. Usa JPG, PNG o WEBP.", "error")
                return redirect(url_for("perfil"))

            ext = archivo.filename.rsplit('.', 1)[1].lower()
            nombre_seguro = secure_filename(f"perfil_{session['id_usuario']}.{ext}")
            ruta_guardado = os.path.join(app.config['UPLOAD_FOLDER'], nombre_seguro)
            archivo.save(ruta_guardado)

            session["foto"] = url_for('static', filename=f'uploads/{nombre_seguro}')
            flash("Se cambió la foto de perfil correctamente", "success")
        else:
            nuevo_nombre = request.form.get("nombre", "").strip()
            nuevo_correo = request.form.get("correo", "").strip()
            nueva_esp = request.form.get("especialidad", "").strip()

            if not (3 <= len(nuevo_nombre) <= 60 and REGEX_NOMBRE_DOCTOR.match(nuevo_nombre)):
                flash("El nombre solo puede contener letras y puntos (sin números).", "error")
                return redirect(url_for("perfil"))

            if not es_correo_valido(nuevo_correo):
                flash("Ingresa un correo electrónico válido.", "error")
                return redirect(url_for("perfil"))

            if not es_solo_letras(nueva_esp, 4, 50):
                flash("La especialidad debe contener solo letras (mínimo 4 caracteres).", "error")
                return redirect(url_for("perfil"))

            cursor = mysql.connection.cursor()
            cursor.execute("""
                UPDATE usuarios SET nombre=%s, correo=%s, especialidad=%s WHERE id=%s
            """, (nuevo_nombre, nuevo_correo, nueva_esp, session["id_usuario"]))
            mysql.connection.commit()
            cursor.close()

            session["nombre"] = nuevo_nombre
            session["correo"] = nuevo_correo
            session["especialidad"] = nueva_esp
            flash("Se guardó correctamente", "success")

        return redirect(url_for("perfil"))

    return render_template("perfil.html", active_page="perfil")


@app.errorhandler(413)
def archivo_demasiado_grande(e):
    flash("La imagen excede el límite permitido de 3 MB.", "error")
    return redirect(url_for("perfil"))


if __name__ == "__main__":
    app.run(port=5000, debug=True)

    