"""
Enunciado:
Desarrolla una API REST utilizando Flask que permita realizar operaciones básicas sobre una biblioteca
con dos modelos relacionados: Autores y Libros.
La API debe exponer los siguientes endpoints:

Autores:
1. `GET /authors`: Devuelve la lista completa de autores.
2. `POST /authors`: Agrega un nuevo autor. El cuerpo de la solicitud debe incluir un JSON con el campo "name".
3. `GET /authors/<author_id>`: Obtiene los detalles de un autor específico y su lista de libros.

Libros:
1. `GET /books`: Devuelve la lista completa de libros.
2. `POST /books`: Agrega un nuevo libro. El cuerpo de la solicitud debe incluir JSON con campos "title", "author_id", y "year" (opcional).
3. `DELETE /books/<book_id>`: Elimina un libro específico por su ID.
4. `PUT /books/<book_id>`: Actualiza la información de un libro existente. El cuerpo puede incluir "title" y/o "year".

Esta versión utiliza Flask-SQLAlchemy como ORM para persistir los datos en una base de datos SQLite.
"""

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


# Models: els mateixos que a l'ej3b1, però heretant de db.Model


class Author(db.Model):
    """
    Modelo de autor usando SQLAlchemy ORM
    Debe tener: id, name y una relación con los libros
    """
    __tablename__ = 'authors'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)

    # author.books -> llista de llibres de l'autor
    books = db.relationship('Book', back_populates='author')

    def to_dict(self):
        """Convierte el autor a un diccionario para la respuesta JSON"""
        # No hi posem els llibres: cada llibre té un autor, que té llibres,
        # que tenen un autor... i no acabaríem mai (recursió infinita)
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

    # book.author -> l'objecte Author del llibre
    author = db.relationship('Author', back_populates='books')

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

    # Endpoints de Autores
    @app.route('/authors', methods=['GET'])
    def get_authors():
        """
        Devuelve la lista completa de autores
        """
        authors = db.session.execute(db.select(Author)).scalars().all()
        return jsonify([author.to_dict() for author in authors]), 200

    @app.route('/authors', methods=['POST'])
    def add_author():
        """
        Agrega un nuevo autor
        El cuerpo de la solicitud debe incluir un JSON con el campo "name"
        """
        data = request.get_json(silent=True) or {}

        # El nom és obligatori: si no hi és, error 400 (petició incorrecta)
        if not data.get('name'):
            return jsonify({'error': 'El campo "name" es obligatorio'}), 400

        author = Author(name=data['name'])
        db.session.add(author)
        db.session.commit()
        return jsonify(author.to_dict()), 201

    @app.route('/authors/<int:author_id>', methods=['GET'])
    def get_author(author_id):
        """
        Obtiene los detalles de un autor específico y su lista de libros
        """
        # get_or_404: si no el troba, Flask respon sol amb un 404
        author = db.get_or_404(Author, author_id)

        # Dades de l'autor + la seva llista de llibres
        result = author.to_dict()
        result['books'] = [book.to_dict() for book in author.books]
        return jsonify(result), 200

    # Endpoints de Libros
    @app.route('/books', methods=['GET'])
    def get_books():
        """
        Devuelve la lista completa de libros
        """
        books = db.session.execute(db.select(Book)).scalars().all()
        return jsonify([book.to_dict() for book in books]), 200

    @app.route('/books', methods=['POST'])
    def add_book():
        """
        Agrega un nuevo libro
        El cuerpo de la solicitud debe incluir JSON con campos "title", "author_id", y "year" (opcional)
        """
        data = request.get_json(silent=True) or {}

        # Camps obligatoris
        if not data.get('title') or data.get('author_id') is None:
            return jsonify({'error': 'Los campos "title" y "author_id" son obligatorios'}), 400

        # L'autor ha d'existir: si no, error 404
        if db.session.get(Author, data['author_id']) is None:
            return jsonify({'error': 'Autor no encontrado'}), 404

        book = Book(
            title=data['title'],
            author_id=data['author_id'],
            year=data.get('year')  # opcional: si no hi és, queda None
        )
        db.session.add(book)
        db.session.commit()
        return jsonify(book.to_dict()), 201

    @app.route('/books/<int:book_id>', methods=['GET'])
    def get_book(book_id):
        """
        Obtiene un libro específico por su ID
        """
        book = db.get_or_404(Book, book_id)
        return jsonify(book.to_dict()), 200

    @app.route('/books/<int:book_id>', methods=['DELETE'])
    def delete_book(book_id):
        """
        Elimina un libro específico por su ID
        """
        book = db.get_or_404(Book, book_id)
        db.session.delete(book)
        db.session.commit()
        # 204 = "fet, i no hi ha res per retornar"
        return '', 204

    @app.route('/books/<int:book_id>', methods=['PUT'])
    def update_book(book_id):
        """
        Actualiza la información de un libro existente
        El cuerpo puede incluir "title" y/o "year"
        """
        book = db.get_or_404(Book, book_id)
        data = request.get_json(silent=True) or {}

        # Només canviem els camps que arriben
        if 'title' in data:
            book.title = data['title']
        if 'year' in data:
            book.year = data['year']

        db.session.commit()
        return jsonify(book.to_dict()), 200

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
