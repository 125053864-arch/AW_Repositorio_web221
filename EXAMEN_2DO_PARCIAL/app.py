

# Importamos Flask y las herramientas que vamos a utilizar
from flask import Flask, redirect, render_template, request, url_for, flash

# Importamos la conexión entre Flask y MySQL
from flask_mysqldb import MySQL


# Creamos nuestra aplicación Flask
app = Flask(__name__)

# Permite que Flask actualice las plantillas HTML automáticamente
app.config["TEMPLATES_AUTO_RELOAD"] = True


# Configuración de la conexión con MySQL (XAMPP)
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'crud_albums'


# Clave necesaria para utilizar mensajes flash
app.secret_key = 'mysecretkey'


# Creamos la conexión con MySQL
mysql = MySQL(app)


# ==========================================
# READ - CONSULTAR TODAS LAS PELÍCULAS
# ==========================================

@app.route('/')
def index():

    # Creamos el cursor para ejecutar consultas SQL
    con = mysql.connection.cursor()

    # Consultamos todos los registros de la tabla
    con.execute('SELECT * FROM tb_albums')

    # Guardamos todos los resultados
    conPeliculas = con.fetchall()

    # Cerramos el cursor
    con.close()

    # Enviamos los registros al archivo index.html
    return render_template('index.html', listPeliculas=conPeliculas)


# ==========================================
# CREATE - GUARDAR UNA PELÍCULA
# ==========================================

@app.route('/guardar', methods=['POST'])
def guardar():

    # Verificamos que el formulario se haya enviado mediante POST
    if request.method == 'POST':

        # Recuperamos los datos enviados desde los inputs HTML
        titulo = request.form['txtTitulo']
        autor = request.form['txtAutor']
        ano = request.form['txtAnio']
        calificacion = request.form['txtCalificacion']
        resena = request.form['txtResena']

        # Mostramos los datos en la terminal
        print(titulo, autor, ano, calificacion, resena)

        # Creamos el cursor para ejecutar SQL
        con = mysql.connection.cursor()

        # Insertamos los datos en la tabla tb_albums
        con.execute(
            'INSERT INTO tb_albums(titulo, autor, ano, calificacion, resena) VALUES(%s,%s,%s,%s,%s)',
            (titulo, autor, ano, calificacion, resena)
        )

        # Guardamos los cambios en MySQL
        mysql.connection.commit()

        # Cerramos el cursor
        con.close()

    # Mostramos un mensaje de confirmación
    flash('La pelicula fue agregada correctamente!')

    # Regresamos a la página principal
    return redirect(url_for('index'))


# ==========================================
# UPDATE - BUSCAR PELÍCULA PARA EDITAR
# ==========================================

@app.route('/editar/<int:id>')
def editar(id):

    # Creamos el cursor
    con = mysql.connection.cursor()

    # Buscamos la película que tenga el ID recibido
    con.execute('SELECT * FROM tb_albums WHERE id=%s', (id,))

    # Recuperamos solamente el registro encontrado
    consultarId = con.fetchone()

    # Cerramos el cursor
    con.close()

    # Enviamos los datos al formulario editarAlbum.html
    return render_template('editarAlbum.html', Pelicula=consultarId)


# ==========================================
# UPDATE - ACTUALIZAR UNA PELÍCULA
# ==========================================

@app.route('/actualizar/<int:id>', methods=['POST'])
def actualizar(id):

    # Verificamos que se haya enviado el formulario
    if request.method == 'POST':

        # Recuperamos los nuevos datos del formulario
        titulo = request.form['txtTitulo']
        autor = request.form['txtAutor']
        ano = request.form['txtAnio']
        calificacion = request.form['txtCalificacion']
        resena = request.form['txtResena']

        # Creamos el cursor
        con = mysql.connection.cursor()

        # Actualizamos los datos del registro que tenga ese ID
        con.execute(
            'UPDATE tb_albums SET titulo=%s, autor=%s, ano=%s, calificacion=%s, resena=%s WHERE id=%s',
            (titulo, autor, ano, calificacion, resena, id)
        )

        # Guardamos los cambios
        mysql.connection.commit()

        # Cerramos el cursor
        con.close()

    # Mostramos un mensaje de confirmación
    flash('Se actualizó la pelicula ' + titulo)

    # Regresamos a la página principal
    return redirect(url_for('index'))


# ==========================================
# DELETE - MOSTRAR PELÍCULA PARA ELIMINAR
# ==========================================

@app.route('/eliminar/<int:id>')
def mostrarEliminar(id):

    # Creamos el cursor
    con = mysql.connection.cursor()

    # Buscamos la película por su ID
    con.execute('SELECT * FROM tb_albums WHERE id=%s', (id,))

    # Recuperamos el registro encontrado
    consultarId = con.fetchone()

    # Cerramos el cursor
    con.close()

    # Mostramos la página de confirmación
    return render_template('EliminarAlbum.html', Pelicula=consultarId)


# ==========================================
# DELETE - ELIMINAR UNA PELÍCULA
# ==========================================

@app.route('/eliminar/<int:id>', methods=['POST'])
def eliminarRegistro(id):

    # Recuperamos el título enviado por el formulario
    titulo = request.form['txtTitulo']

    # Creamos el cursor
    con = mysql.connection.cursor()

    # Eliminamos el registro que tenga el ID recibido
    con.execute('DELETE FROM tb_albums WHERE id=%s', (id,))

    # Guardamos los cambios en MySQL
    mysql.connection.commit()

    # Cerramos el cursor
    con.close()

    # Mostramos un mensaje de confirmación
    flash('Se eliminó la pelicula ' + titulo)

    # Regresamos a la página principal
    return redirect(url_for('index'))


# ==========================================
# INICIAR LA APLICACIÓN
# ==========================================

if __name__ == '__main__':

    # Ejecutamos el servidor en modo de depuración
    app.run(debug=True)
