"""
Enunciado:
En este ejercicio, crearás una API REST sencilla con validación de esquema JSON para los endpoints POST.
La validación de esquemas JSON asegura que los datos enviados por los clientes cumplan con la estructura
y requisitos esperados antes de procesarlos.

Tareas:
1. Implementar validación de esquema JSON para el endpoint POST /authors
   usando el archivo author_schema.json
2. Implementar validación de esquema JSON para el endpoint POST /books
   usando el archivo book_schema.json
3. Devolver errores apropiados cuando los datos enviados no cumplan con los esquemas

Requerimientos de error:
- Si los datos no cumplen con el esquema JSON, debes devolver un error HTTP 400 (Bad Request)
- Para el endpoint /books, si el autor_id no existe, debes devolver un error HTTP 404 (Not Found)
- Debes incluir mensajes claros que indiquen la naturaleza del error

Esta versión utiliza Flask-SQLAlchemy como ORM para persistir los datos en una base de datos SQLite
y la biblioteca jsonschema para la validación de los datos de entrada.
"""

import os
import json
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from jsonschema import validate, ValidationError

# Carpeta on és aquest fitxer (i també els fitxers .json dels esquemes)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Configura la base de datos
db = SQLAlchemy()


def cargar_json(nombre_fichero):
    """Función auxiliar: lee un fichero JSON de la carpeta del ejercicio"""
    ruta = os.path.join(BASE_DIR, nombre_fichero)
    with open(ruta, 'r', encoding='utf-8') as fichero:
        return json.load(fichero)


class Author(db.Model):
    """
    Modelo de autor usando SQLAlchemy ORM
    Debe tener: id, name y una relación con los libros
    """
    __tablename__ = 'authors'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)

    books = db.relationship('Book', back_populates='author')

    @classmethod
    def load_schema(cls):
        """Carga el esquema JSON para validar datos de autor"""
        return cargar_json('author_schema.json')

    @classmethod
    def check_schema(cls, data):
        """Valida los datos contra el esquema JSON de autor"""
        # Si les dades no compleixen l'esquema, validate llança ValidationError
        validate(instance=data, schema=cls.load_schema())

    def to_dict(self):
        """Convierte el autor a un diccionario para la respuesta JSON"""
        return {'id': self.id, 'name': self.name}


class Book(db.Model):
    """
    Modelo de libro usando SQLAlchemy ORM
    Debe tener: id, title, year (opcional), author_id y relación con el autor
    """
    __tablename__ = 'books'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    year = db.Column(db.Integer, nullable=True)
    author_id = db.Column(db.Integer, db.ForeignKey('authors.id'), nullable=False)

    author = db.relationship('Author', back_populates='books')

    @classmethod
    def load_schema(cls):
        """ Carga el esquema JSON para validar datos de libro """
        return cargar_json('book_schema.json')

    @classmethod
    def check_schema(cls, data):
        """Valida los datos contra el esquema JSON de libro"""
        validate(instance=data, schema=cls.load_schema())

    def to_dict(self):
        """Convierte el libro a un diccionario para la respuesta JSON"""
        return {
            'id': self.id,
            'title': self.title,
            'year': self.year,
            'author_id': self.author_id
        }


def create_app():
    """
    Crea y configura la aplicación Flask con SQLAlchemy
    """
    app = Flask(__name__)

    # Configuración de la base de datos SQLite en memoria
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Inicializa la base de datos con la aplicación
    db.init_app(app)

    # Crea todas las tablas en la base de datos
    with app.app_context():
        db.create_all()

    @app.route('/authors', methods=['POST'])
    def add_author():
        """
        Agrega un nuevo autor con validación de esquema JSON
        """
        # 1. Dades de la petició (None si no és un JSON vàlid;
        #    l'esquema ja ho detectarà perquè espera un objecte)
        data = request.get_json(silent=True)

        # 2-3. Validem amb l'esquema; si falla, error 400 amb el motiu
        try:
            Author.check_schema(data)
        except ValidationError as e:
            return jsonify({'error': f'Datos no válidos: {e.message}'}), 400

        # 4-5. Creem l'autor i el desem
        author = Author(name=data['name'])
        db.session.add(author)
        db.session.commit()

        # 6. Retornem l'autor creat
        return jsonify(author.to_dict()), 201

    @app.route('/books', methods=['POST'])
    def add_book():
        """
        Agrega un nuevo libro con validación de esquema JSON
        """
        # 1. Dades de la petició
        data = request.get_json(silent=True)

        # 2-3. Validem amb l'esquema; si falla, error 400
        try:
            Book.check_schema(data)
        except ValidationError as e:
            return jsonify({'error': f'Datos no válidos: {e.message}'}), 400

        # 4. L'autor ha d'existir; si no, error 404
        if db.session.get(Author, data['author_id']) is None:
            return jsonify({'error': 'No existe un autor con el id proporcionado'}), 404

        # 5-6. Creem el llibre (year és opcional) i el desem
        book = Book(
            title=data['title'],
            author_id=data['author_id'],
            year=data.get('year')
        )
        db.session.add(book)
        db.session.commit()

        # 7. Retornem el llibre creat
        return jsonify(book.to_dict()), 201

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
