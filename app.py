from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
# Importamos la nueva clase de formulario y librerías para tokens
from forms import RegistrationForm, EditForm, LoginForm, PasswordChangeForm, PasswordResetRequestForm, PasswordResetForm, ContactForm
import secrets
from datetime import datetime, timedelta

# Crea la instancia de la aplicación Flask
app = Flask(__name__)
# Configura la aplicación con una clave secreta para la seguridad
app.config['SECRET_KEY'] = 'mi_clave_secreta' 
# Configura la conexión a MySQL
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'db_crud_python'

# Inicializa la conexión a MySQL
mysql = MySQL(app)

# ============================================
#             RUTAS DE LA APLICACIÓN
# ============================================

# Ruta para la página de inicio
@app.route('/')
def index():
    return render_template('index.html')

# Ruta para el registro de usuarios
@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    
    if form.validate_on_submit():
        try:
            nombre = form.nombre.data
            email = form.email.data
            password = form.password.data
            
            hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
            
            cursor = mysql.connection.cursor()
            sql = "INSERT INTO usuarios (nombre, email, password) VALUES (%s, %s, %s)"
            cursor.execute(sql, (nombre, email, hashed_password))
            mysql.connection.commit()
            cursor.close()
            
            flash('¡Registro exitoso! Ya puedes iniciar sesión.', 'success')
            return redirect(url_for('index'))
            
        except Exception as e:
            flash(f'Ocurrió un error al registrar el usuario: {e}', 'danger')
            return redirect(url_for('register'))
            
    return render_template('register.html', form=form)

# Ruta para la página de perfil
@app.route('/profile')
def profile():
    if 'user_id' not in session:
        flash('Debes iniciar sesión para ver tu perfil.', 'danger')
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id_usuario, nombre, email FROM usuarios WHERE id_usuario = %s", (session['user_id'],))
    user = cursor.fetchone()
    cursor.close()

    if not user:
        session.pop('user_id', None)
        session.pop('is_admin', None)
        flash('Tu sesión ha expirado o el usuario no existe.', 'danger')
        return redirect(url_for('login'))

    return render_template('profile.html', user=user)

# Ruta para el Panel de Administración
@app.route('/admin')
def admin():
    if session.get('is_admin') != 1:
        flash('Acceso denegado. No tienes permisos de administrador.', 'danger')
        return redirect(url_for('index'))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id_usuario, nombre, email, is_admin FROM usuarios")
    all_users = cursor.fetchall()
    cursor.close()

    return render_template('admin.html', users=all_users)

# Ruta para la edición de usuarios (Operación Actualizar - UPDATE)
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):
    if 'user_id' not in session:
        flash('Debes iniciar sesión para editar un usuario.', 'danger')
        return redirect(url_for('login'))
        
    if session.get('is_admin') != 1 and id != session['user_id']:
        flash('No tienes permiso para editar este perfil.', 'danger')
        return redirect(url_for('profile'))

    form = EditForm()

    if form.validate_on_submit():
        try:
            nombre = form.nombre.data
            email = form.email.data
            password = form.password.data
            
            cursor = mysql.connection.cursor()

            if password:
                hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
                sql = "UPDATE usuarios SET nombre = %s, email = %s, password = %s WHERE id_usuario = %s"
                cursor.execute(sql, (nombre, email, hashed_password, id))
            else:
                sql = "UPDATE usuarios SET nombre = %s, email = %s WHERE id_usuario = %s"
                cursor.execute(sql, (nombre, email, id))

            mysql.connection.commit()
            cursor.close()
            
            flash('Usuario actualizado correctamente.', 'success')
            return redirect(url_for('profile'))
        except Exception as e:
            flash(f'Ocurrió un error al actualizar el usuario: {e}', 'danger')
            return redirect(url_for('edit', id=id))

    else:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM usuarios WHERE id_usuario = %s", (id,))
        user = cursor.fetchone()
        cursor.close()
        if user:
            form.nombre.data = user[1]
            form.email.data = user[2]
        else:
            flash('Usuario no encontrado.', 'danger')
            return redirect(url_for('profile'))

    return render_template('edit.html', form=form)

# Ruta para la eliminación de usuarios (Operación Eliminar - DELETE)
@app.route('/delete/<int:id>')
def delete(id):
    if 'user_id' not in session:
        flash('Debes iniciar sesión para eliminar un usuario.', 'danger')
        return redirect(url_for('login'))
        
    if session.get('is_admin') != 1:
        flash('No tienes permiso para eliminar usuarios.', 'danger')
        return redirect(url_for('profile'))

    if id == session['user_id']:
        flash('No puedes eliminar tu propia cuenta.', 'danger')
        return redirect(url_for('profile'))

    try:
        cursor = mysql.connection.cursor()
        sql = "DELETE FROM usuarios WHERE id_usuario = %s"
        cursor.execute(sql, (id,))
        mysql.connection.commit()
        cursor.close()
        
        flash('Usuario eliminado correctamente.', 'success')
        
    except Exception as e:
        flash(f'Ocurrió un error al eliminar el usuario: {e}', 'danger')
        
    return redirect(url_for('admin'))

# Ruta para el inicio de sesión
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        try:
            email = form.email.data
            password = form.password.data

            cursor = mysql.connection.cursor()
            cursor.execute("SELECT id_usuario, password, is_admin FROM usuarios WHERE email = %s", (email,))
            user_data = cursor.fetchone()
            cursor.close()

            if user_data:
                user_id, hashed_password, is_admin = user_data
                if check_password_hash(hashed_password, password):
                    session['user_id'] = user_id 
                    session['is_admin'] = is_admin
                    flash('¡Inicio de sesión exitoso!', 'success')
                    return redirect(url_for('profile'))
                else:
                    flash('Contraseña incorrecta.', 'danger')
            else:
                flash('Correo electrónico no encontrado.', 'danger')

        except Exception as e:
            flash(f'Ocurrió un error: {e}', 'danger')
    
    return render_template('login.html', form=form)

# Ruta para cerrar la sesión
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('is_admin', None)
    flash('Has cerrado sesión correctamente.', 'success')
    return redirect(url_for('index'))

# Ruta para cambiar la contraseña del usuario logueado
@app.route('/change_password', methods=['GET', 'POST'])
def change_password():
    if 'user_id' not in session:
        flash('Debes iniciar sesión para cambiar tu contraseña.', 'danger')
        return redirect(url_for('login'))

    form = PasswordChangeForm()

    if form.validate_on_submit():
        user_id = session['user_id']
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT password FROM usuarios WHERE id_usuario = %s", (user_id,))
        user_data = cursor.fetchone()

        if user_data and check_password_hash(user_data[0], form.old_password.data):
            hashed_new_password = generate_password_hash(form.new_password.data, method='pbkdf2:sha256')
            cursor.execute("UPDATE usuarios SET password = %s WHERE id_usuario = %s", (hashed_new_password, user_id))
            mysql.connection.commit()
            flash('Contraseña cambiada exitosamente.', 'success')
            return redirect(url_for('profile'))
        else:
            flash('La contraseña actual es incorrecta.', 'danger')
            
        cursor.close()

    return render_template('change_password.html', form=form)

# NUEVAS RUTAS para la recuperación de contraseña
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    form = PasswordResetRequestForm()
    if form.validate_on_submit():
        email = form.email.data
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id_usuario FROM usuarios WHERE email = %s", (email,))
        user = cursor.fetchone()
        
        if user:
            # Generamos un token seguro y con fecha de expiración
            token = secrets.token_urlsafe(32)
            expiration_time = datetime.now() + timedelta(minutes=15)
            
            # Guardamos el token y la fecha de expiración en la base de datos
            cursor.execute("UPDATE usuarios SET reset_token = %s, reset_token_expiration = %s WHERE id_usuario = %s", (token, expiration_time, user[0]))
            mysql.connection.commit()
            
            # Simulamos el envío de correo con un mensaje flash
            reset_link = url_for('reset_password', token=token, _external=True)
            flash(f'Se ha enviado un enlace de recuperación a tu correo. Por favor, revisa tu bandeja de entrada. Enlace de prueba (copia y pega en tu navegador): {reset_link}', 'info')
        else:
            flash('Si el correo electrónico existe, se ha enviado un enlace de recuperación.', 'info') # Mensaje genérico por seguridad
            
        cursor.close()
        return redirect(url_for('login'))

    return render_template('forgot_password.html', form=form)

@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id_usuario FROM usuarios WHERE reset_token = %s AND reset_token_expiration > NOW()", (token,))
    user = cursor.fetchone()

    if not user:
        flash('El enlace de restablecimiento es inválido o ha expirado.', 'danger')
        return redirect(url_for('login'))
        
    form = PasswordResetForm()

    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data, method='pbkdf2:sha256')
        
        # Actualizamos la contraseña y limpiamos el token de la base de datos
        cursor.execute("UPDATE usuarios SET password = %s, reset_token = NULL, reset_token_expiration = NULL WHERE id_usuario = %s", (hashed_password, user[0]))
        mysql.connection.commit()
        flash('Tu contraseña ha sido restablecida exitosamente. Ya puedes iniciar sesión.', 'success')
        cursor.close()
        return redirect(url_for('login'))

    cursor.close()
    return render_template('reset_password.html', form=form, token=token)

# RUTA de contacto actualizada
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        try:
            nombre = form.nombre.data
            email = form.email.data
            comentario = form.comentario.data

            cursor = mysql.connection.cursor()
            sql = "INSERT INTO comentarios (nombre, email, comentario) VALUES (%s, %s, %s)"
            cursor.execute(sql, (nombre, email, comentario))
            mysql.connection.commit()
            cursor.close()

            flash('¡Gracias por tu comentario! Nos pondremos en contacto contigo pronto.', 'success')
            return redirect(url_for('index'))
            
        except Exception as e:
            flash(f'Ocurrió un error al enviar el comentario: {e}', 'danger')
            return redirect(url_for('contact'))
            
    return render_template('contact.html', form=form)


# ============================================
#             EJECUCIÓN DE LA APP
# ============================================

if __name__ == '__main__':
    app.run(debug=True)
