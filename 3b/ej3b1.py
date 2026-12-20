"""
Enunciado:
En este ejercicio aprenderás a utilizar SQLAlchemy como ORM (Object-Relational Mapper)
independiente de cualquier framework web. SQLAlchemy es una biblioteca potente
que permite trabajar con bases de datos relacionales utilizando objetos de Python.

Tarea:
Implementa un sistema simple de gestión de biblioteca utilizando SQLAlchemy para:
1. Crear modelos para Libros y Autores con una relación entre ellos
2. Realizar operaciones CRUD (Crear, Leer, Actualizar, Eliminar)
3. Realizar consultas básicas y avanzadas

Este ejercicio se enfoca en SQLAlchemy Core y ORM sin depender de Flask u otro framework web.
"""

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, joinedload

# Crea el motor de base de datos (usamos SQLite en memoria para simplificar)
engine = create_engine('sqlite:///:memory:', echo=True)

# Crea la clase Base para los modelos declarativos
Base = declarative_base()


# Models: cada classe és una taula i cada objecte és una fila

class Author(Base):
    """Modelo de la tabla 'authors'"""
    __tablename__ = 'authors'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)

    # Relació: author.books és la llista de llibres d'aquest autor.
    # back_populates connecta aquesta relació amb Book.author (i al revés)
    books = relationship("Book", back_populates="author")

    def __repr__(self):
        return f"<Author {self.name}>"


class Book(Base):
    """Modelo de la tabla 'books'"""
    __tablename__ = 'books'

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    year = Column(Integer, nullable=True)  # opcional
    # Clau forana: apunta a l'id de la taula authors
    author_id = Column(Integer, ForeignKey('authors.id'), nullable=False)

    # Relació: book.author és l'objecte Author d'aquest llibre
    author = relationship("Author", back_populates="books")

    def __repr__(self):
        return f"<Book {self.title}>"


# Función para configurar la base de datos
def setup_database():
    """Configura la base de datos y crea las tablas"""
    # Crea a la base de dades totes les taules dels models que hereten de Base
    Base.metadata.create_all(engine)


# Función para crear datos de ejemplo
def create_sample_data(session):
    """Crea datos de ejemplo en la base de datos"""
    # Dos autors
    garcia_marquez = Author(name="Gabriel García Márquez")
    allende = Author(name="Isabel Allende")

    # Tres llibres. En posar author=..., SQLAlchemy omple sol l'author_id
    llibres = [
        Book(title="Cien años de soledad", year=1967, author=garcia_marquez),
        Book(title="El amor en los tiempos del cólera", year=1985, author=garcia_marquez),
        Book(title="La casa de los espíritus", year=1982, author=allende),
    ]

    # Ho afegim tot a la sessió i ho desem
    session.add_all([garcia_marquez, allende] + llibres)
    session.commit()


# Funciones para operaciones CRUD
def create_book(session, title, author_name, year=None):
    """
    Crea un nuevo libro con su autor
    Si el autor ya existe, se utiliza el existente
    """
    # Busquem si ja existeix un autor amb aquest nom
    author = session.query(Author).filter_by(name=author_name).first()

    # Si no existeix, en creem un de nou
    if author is None:
        author = Author(name=author_name)
        session.add(author)

    # Creem el llibre associat a l'autor
    book = Book(title=title, year=year, author=author)
    session.add(book)
    session.commit()

    return book


def get_all_books(session):
    """Obtiene todos los libros con sus autores"""
    # joinedload(Book.author) porta els autors en la mateixa consulta (amb un JOIN)
    # en lloc de fer una consulta nova per a cada llibre
    return session.query(Book).options(joinedload(Book.author)).all()


def get_book_by_id(session, book_id):
    """Obtiene un libro específico por su ID"""
    # session.get busca per clau primària; si no el troba, retorna None
    return session.get(Book, book_id)


def update_book(session, book_id, new_title=None, new_year=None):
    """Actualiza la información de un libro existente"""
    book = session.get(Book, book_id)
    if book is None:
        return None

    # Només canviem els camps que tenen un valor nou
    if new_title is not None:
        book.title = new_title
    if new_year is not None:
        book.year = new_year

    # SQLAlchemy ja sap què ha canviat: només cal fer commit
    session.commit()
    return book


def delete_book(session, book_id):
    """Elimina un libro de la base de datos"""
    book = session.get(Book, book_id)
    if book is not None:
        session.delete(book)
        session.commit()


def find_books_by_author(session, author_name):
    """Busca libros por el nombre del autor"""
    # join(Book.author) uneix llibres i autors; filter es queda amb l'autor demanat
    return (
        session.query(Book)
        .join(Book.author)
        .filter(Author.name == author_name)
        .all()
    )


# Función principal para demostrar el uso de SQLAlchemy
def main():
    """Función principal que demuestra el uso de SQLAlchemy"""
    # Crea un motor y una sesión
    Session = sessionmaker(bind=engine)
    session = Session()

    # Configura la base de datos
    setup_database()

    try:
        # Crea datos de ejemplo
        create_sample_data(session)

        # Demuestra las operaciones CRUD
        print("\n--- Todos los libros ---")
        books = get_all_books(session)
        for book in books:
            print(f"Libro: {book.title}, Año: {book.year}, Autor: {book.author.name}")

        print("\n--- Crear un nuevo libro ---")
        new_book = create_book(session, "Nuevo libro de ejemplo", "Autor de Prueba", 2025)
        print(f"Libro creado: {new_book.title} por {new_book.author.name}")

        print("\n--- Buscar libro por ID ---")
        book = get_book_by_id(session, 1)
        if book:
            print(f"Libro encontrado: {book.title} por {book.author.name}")

        print("\n--- Actualizar libro ---")
        updated_book = update_book(session, 1, new_title="Título Actualizado", new_year=2026)
        if updated_book:
            print(f"Libro actualizado: {updated_book.title}, Año: {updated_book.year}")

        print("\n--- Buscar libros por autor ---")
        author_books = find_books_by_author(session, "Autor de Prueba")
        for book in author_books:
            print(f"Libro: {book.title}, Año: {book.year}")

        print("\n--- Eliminar libro ---")
        delete_book(session, 2)
        print("Libro eliminado. Lista actualizada de libros:")
        for book in get_all_books(session):
            print(f"Libro: {book.title}, Autor: {book.author.name}")
    finally:
        # Cierra la sesión
        session.close()


if __name__ == "__main__":
    main()

