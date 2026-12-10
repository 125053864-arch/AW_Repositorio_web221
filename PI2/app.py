import os
import re
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_mysqldb import MySQL

app = Flask(__name__)

# Configuración de conexión a MySQL (XAMPP / phpMyAdmin) y llave de sesión
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'Proyecto'
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.secret_key = 'mysecretkey'

mysql = MySQL(app)

# Carpeta local 'static/perfiles' de PI_completo para fotos de perfil
CARPETA_PERFILES = os.path.join(app.root_path, 'static', 'perfiles')
os.makedirs(CARPETA_PERFILES, exist_ok=True)


EXTENSIONES_PERMITIDAS = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}


def es_imagen_valida(nombre_archivo):
    """Verifica que el archivo seleccionado desde el explorador tenga una extensión de imagen permitida."""
    _, ext = os.path.splitext(nombre_archivo.lower())
    return ext in EXTENSIONES_PERMITIDAS


# ==========================================
# FUNCIONES DE VALIDACIÓN EN BACKEND 
# ==========================================

REGEX_LETRAS = re.compile(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$")
REGEX_CORREO = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def es_solo_letras(texto, min_len=2, max_len=60):
    texto = (texto or "").strip()
    return min_len <= len(texto) <= max_len and bool(REGEX_LETRAS.match(texto))


def es_correo_valido(correo):
    correo = (correo or "").strip()
    return len(correo) <= 60 and bool(REGEX_CORREO.match(correo))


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
                usuarios.especialidad,
                usuarios.foto_perfil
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
            session["foto_perfil"] = usuario[8] or "default_perfil.png"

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

        # Validaciones estrictas heredadas de PI1copy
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
            INSERT INTO usuarios (nombre, apellido_p, apellido_m, correo, password, id_rol, foto_perfil)
            VALUES (%s, %s, %s, %s, %s, %s, 'default_perfil.png')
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
# DASHBOARD PRINCIPAL (/home) - PI_completo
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


# ==========================================
# MÓDULO DE PACIENTES E HISTORIAL MÉDICO (PI_completo)
# ==========================================

@app.route("/pacientes")
def pacientes():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    busqueda = request.args.get("q", "").strip()
    cursor = mysql.connection.cursor()
    query_base = """
        SELECT 
            p.id, 
            p.nombre, 
            p.edad, 
            p.correo,
            COALESCE(p.tipo_sangre, 'O+') AS tipo_sangre,
            COALESCE(p.genero, 'No especificado') AS genero,
            COALESCE(p.enfermedades, 'Ninguna registrada') AS enfermedades,
            COALESCE(p.estado_mental, 'Estable') AS estado_mental,
            COALESCE((SELECT DATE_FORMAT(MAX(fecha), '%%d/%%m/%%Y') FROM consultas WHERE id_paciente = p.id), 'Sin consultas previas') AS ultima_consulta
        FROM pacientes p
    """
    if busqueda:
        cursor.execute(query_base + """
            WHERE p.nombre LIKE %s OR p.correo LIKE %s
            ORDER BY p.id DESC
        """, (f"%{busqueda}%", f"%{busqueda}%"))
    else:
        cursor.execute(query_base + " ORDER BY p.id DESC")
    lista_pacientes = cursor.fetchall()
    cursor.close()

    return render_template("pacientes.html", active_page="pacientes", pacientes=lista_pacientes, busqueda=busqueda)


@app.route("/pacientes/agregar", methods=["POST"])
def agregar_paciente():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    nombre = request.form["nombre"]
    edad = request.form["edad"]
    correo = request.form["correo"]
    tipo_sangre = request.form.get("tipo_sangre", "O+")
    genero = request.form.get("genero", "No especificado")
    enfermedades = request.form.get("enfermedades", "").strip() or "Ninguna registrada"
    estado_mental = request.form.get("estado_mental", "Estable")

    cursor = mysql.connection.cursor()
    cursor.execute("""
        INSERT INTO pacientes (nombre, edad, correo, tipo_sangre, genero, enfermedades, estado_mental) 
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (nombre, edad, correo, tipo_sangre, genero, enfermedades, estado_mental))
    mysql.connection.commit()
    cursor.close()

    flash("Se agregó correctamente al paciente", "success")
    return redirect(url_for("pacientes"))


@app.route("/pacientes/editar/<int:id>", methods=["POST"])
def editar_paciente(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    nombre = request.form["nombre"]
    edad = request.form["edad"]
    correo = request.form["correo"]
    tipo_sangre = request.form.get("tipo_sangre", "O+")
    genero = request.form.get("genero", "No especificado")
    enfermedades = request.form.get("enfermedades", "").strip() or "Ninguna registrada"
    estado_mental = request.form.get("estado_mental", "Estable")

    cursor = mysql.connection.cursor()
    cursor.execute("""
        UPDATE pacientes 
        SET nombre=%s, edad=%s, correo=%s, tipo_sangre=%s, genero=%s, enfermedades=%s, estado_mental=%s 
        WHERE id=%s
    """, (nombre, edad, correo, tipo_sangre, genero, enfermedades, estado_mental, id))
    mysql.connection.commit()
    cursor.close()

    flash("Se editó correctamente al paciente", "success")
    return redirect(url_for("pacientes"))


@app.route("/pacientes/eliminar/<int:id>", methods=["POST"])
def eliminar_paciente(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM pacientes WHERE id = %s", (id,))
    mysql.connection.commit()
    cursor.close()

    flash("Se eliminó correctamente al paciente", "success")
    return redirect(url_for("pacientes"))


# ==========================================
# MÓDULO DE CITAS (ADAPTADO DE PI1copy)
# ==========================================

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


# ==========================================
# MÓDULO DE CONSULTA PSICOLÓGICA (PI_completo)
# ==========================================

@app.route("/consulta", methods=["GET", "POST"])
def consulta():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    if request.method == "POST":
        tipo = request.form.get("tipo_registro", "nota")
        contenido = request.form.get("contenido", "")
        estado_emocional = request.form.get("estado_emocional", "Feliz")
        id_paciente = request.form.get("id_paciente", 1)

        cursor.execute("""
            INSERT INTO consultas (id_paciente, fecha, tipo, contenido, estado_emocional)
            VALUES (%s, CURDATE(), %s, %s, %s)
        """, (id_paciente, tipo, contenido, estado_emocional))
        mysql.connection.commit()
        cursor.close()

        flash("Se guardó correctamente", "success")
        return redirect(url_for("consulta"))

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


# ==========================================
# MÓDULO DE PERFIL (CARGA DESDE EXPLORADOR DE ARCHIVOS)
# ==========================================

@app.route("/perfil", methods=["GET", "POST"])
def perfil():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        accion = request.form.get("accion")
        cursor = mysql.connection.cursor()
        if accion == "foto":
            # Cómo funciona la recepción desde el explorador de archivos en Flask:
            # 1. El navegador envía el archivo binario dentro del diccionario request.files
            #    gracias a que el <form> tiene enctype="multipart/form-data" y un <input type="file" name="foto">.
            archivo = request.files.get("foto")

            if not archivo or archivo.filename == "":
                cursor.close()
                flash("Por favor selecciona una imagen desde tu explorador de archivos.", "error")
                return redirect(url_for("perfil"))

            if not es_imagen_valida(archivo.filename):
                cursor.close()
                flash("Formato no válido. Selecciona una imagen PNG, JPG, JPEG, GIF o WEBP.", "error")
                return redirect(url_for("perfil"))

            # 2. secure_filename() limpia el nombre original para evitar caracteres peligrosos
            #    y se antepone el ID del usuario para evitar colisiones entre distintos usuarios.
            nombre_limpio = secure_filename(archivo.filename)
            nombre_final = f"perfil_{session['id_usuario']}_{nombre_limpio}"
            ruta_destino = os.path.join(CARPETA_PERFILES, nombre_final)

            # 3. archivo.save() escribe los bytes recibidos directamente en 'static/perfiles/'
            #    para que Flask pueda servirla posteriormente con url_for('static', ...).
            archivo.save(ruta_destino)

            # 4. Se actualiza el nombre del archivo en MySQL y en la variable de sesión activa.
            cursor.execute("UPDATE usuarios SET foto_perfil=%s WHERE id=%s", (nombre_final, session["id_usuario"]))
            mysql.connection.commit()
            session["foto_perfil"] = nombre_final
            flash("Se actualizó la foto de perfil correctamente", "success")
        else:
            nuevo_nombre = request.form.get("nombre", session["nombre"])
            nuevo_correo = request.form.get("correo", session.get("correo", ""))
            nueva_esp = request.form.get("especialidad", "Psicología Clínica")

            cursor.execute("""
                UPDATE usuarios SET nombre=%s, correo=%s, especialidad=%s WHERE id=%s
            """, (nuevo_nombre, nuevo_correo, nueva_esp, session["id_usuario"]))
            mysql.connection.commit()

            session["nombre"] = nuevo_nombre
            session["correo"] = nuevo_correo
            session["especialidad"] = nueva_esp
            flash("Se guardó correctamente", "success")

        cursor.close()
        return redirect(url_for("perfil"))

    return render_template("perfil.html", active_page="perfil")


if __name__ == "__main__":
    app.run(port=5000, debug=True)
