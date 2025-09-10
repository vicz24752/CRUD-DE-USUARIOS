# Usa una imagen base oficial de Python
FROM python:3.9-slim-buster

# Establece el directorio de trabajo dentro del contenedor
WORKDIR /app

# Copia el archivo de requisitos e instala las dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia el resto de los archivos de la aplicación
COPY . .

# Expone el puerto que usará Flask
EXPOSE 5000

# Define la variable de entorno para que Flask sepa dónde está la aplicación
ENV FLASK_APP=app.py

# Inicia la aplicación con Gunicorn para producción
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]