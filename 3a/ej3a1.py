"""
Enunciado:
En este ejercicio aprenderás a utilizar la biblioteca sqlite3 de Python para trabajar
con bases de datos SQLite. SQLite es una base de datos liviana que no requiere un servidor
y almacena la base de datos completa en un solo archivo.

Tareas:
1. Conectar a una base de datos SQLite
2. Crear tablas usando SQL
3. Insertar, actualizar, consultar y eliminar datos
4. Manejar transacciones y errores

Este ejercicio se enfoca en las operaciones básicas de SQL desde Python sin utilizar un ORM.
"""

import sqlite3

# Ruta de la base de datos (en memoria para este ejemplo)
# Para una base de datos en archivo, usar: 'biblioteca.db'
DB_PATH = ':memory:'


def crear_conexion():
    """
    Crea y devuelve una conexión a la base de datos SQLite
    """
    # sqlite3.connect obre (o crea) la base de dades.
    # Amb ':memory:' la base de dades viu només a la memòria RAM.
    conexion = sqlite3.connect(DB_PATH)
    return conexion


def crear_tablas(conexion):
    """
    Crea las tablas necesarias para la biblioteca:
    - autores: id (entero, clave primaria), nombre (texto, no nulo)
    - libros: id (entero, clave primaria), titulo (texto, no nulo),
              anio (entero), autor_id (entero, clave foránea a autores.id)
    """
    cursor = conexion.cursor()
    # Taula d'autors: l'id es genera sol (1, 2, 3...)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS autores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL
        )
    """)
    # Taula de llibres: autor_id apunta a l'id de la taula autores
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS libros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            anio INTEGER,
            autor_id INTEGER,
            FOREIGN KEY (autor_id) REFERENCES autores (id)
        )
    """)
    conexion.commit()


def insertar_autores(conexion, autores):
    """
    Inserta varios autores en la tabla 'autores'
    Parámetro autores: Lista de tuplas (nombre,)
    """
    cursor = conexion.cursor()
    # executemany repeteix l'INSERT per a cada tupla de la llista.
    # El ? és un "forat" que omple sqlite3 de manera segura.
    cursor.executemany("INSERT INTO autores (nombre) VALUES (?)", autores)
    conexion.commit()


def insertar_libros(conexion, libros):
    """
    Inserta varios libros en la tabla 'libros'
    Parámetro libros: Lista de tuplas (titulo, anio, autor_id)
    """
    cursor = conexion.cursor()
    cursor.executemany(
        "INSERT INTO libros (titulo, anio, autor_id) VALUES (?, ?, ?)",
        libros
    )
    conexion.commit()


def consultar_libros(conexion):
    """
    Consulta todos los libros y muestra título, año y nombre del autor
    """
    cursor = conexion.cursor()
    # JOIN uneix cada llibre amb el seu autor (libros.autor_id = autores.id)
    cursor.execute("""
        SELECT libros.titulo, libros.anio, autores.nombre
        FROM libros
        JOIN autores ON libros.autor_id = autores.id
        ORDER BY libros.id
    """)
    for titulo, anio, autor in cursor.fetchall():
        print(f"{titulo} ({anio}) - {autor}")


def buscar_libros_por_autor(conexion, nombre_autor):
    """
    Busca libros por el nombre del autor
    """
    cursor = conexion.cursor()
    cursor.execute("""
        SELECT libros.titulo, libros.anio
        FROM libros
        JOIN autores ON libros.autor_id = autores.id
        WHERE autores.nombre = ?
    """, (nombre_autor,))
    # fetchall retorna una llista de tuples (titulo, anio)
    return cursor.fetchall()


def actualizar_libro(conexion, id_libro, nuevo_titulo=None, nuevo_anio=None):
    """
    Actualiza la información de un libro existente
    """
    # Anem guardant només les parts que s'han de canviar
    campos = []
    valores = []
    if nuevo_titulo is not None:
        campos.append("titulo = ?")
        valores.append(nuevo_titulo)
    if nuevo_anio is not None:
        campos.append("anio = ?")
        valores.append(nuevo_anio)

    # Si no hi ha res per canviar, no fem res
    if not campos:
        return

    valores.append(id_libro)
    consulta = f"UPDATE libros SET {', '.join(campos)} WHERE id = ?"
    cursor = conexion.cursor()
    cursor.execute(consulta, valores)
    conexion.commit()


def eliminar_libro(conexion, id_libro):
    """
    Elimina un libro por su ID
    """
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM libros WHERE id = ?", (id_libro,))
    conexion.commit()


def ejemplo_transaccion(conexion):
    """
    Demuestra el uso de transacciones para operaciones agrupadas
    """
    try:
        # 1. Comencem la transacció: tot el que ve ara va "en bloc"
        conexion.execute("BEGIN TRANSACTION")
        # 2. Diverses operacions: un autor nou i un llibre seu
        cursor = conexion.cursor()
        cursor.execute(
            "INSERT INTO autores (nombre) VALUES (?)", ("Julio Cortázar",)
        )
        nuevo_autor_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO libros (titulo, anio, autor_id) VALUES (?, ?, ?)",
            ("Rayuela", 1963, nuevo_autor_id)
        )
        # 3. Si tot ha anat bé, ho desem tot de cop
        conexion.commit()
        print("Transacción completada correctamente")
    except sqlite3.Error as e:
        # 4. Si alguna cosa falla, ho desfem tot
        conexion.rollback()
        print(f"Error en la transacción, cambios revertidos: {e}")


if __name__ == "__main__":
    try:
        # Crear una conexión
        conexion = crear_conexion()

        print("Creando tablas...")
        crear_tablas(conexion)

        # Insertar autores
        autores = [
            ("Gabriel García Márquez",),
            ("Isabel Allende",),
            ("Jorge Luis Borges",)
        ]
        insertar_autores(conexion, autores)
        print("Autores insertados correctamente")

        # Insertar libros
        libros = [
            ("Cien años de soledad", 1967, 1),
            ("El amor en los tiempos del cólera", 1985, 1),
            ("La casa de los espíritus", 1982, 2),
            ("Paula", 1994, 2),
            ("Ficciones", 1944, 3),
            ("El Aleph", 1949, 3)
        ]
        insertar_libros(conexion, libros)
        print("Libros insertados correctamente")

        print("\n--- Lista de todos los libros con sus autores ---")
        consultar_libros(conexion)

        print("\n--- Búsqueda de libros por autor ---")
        nombre_autor = "Gabriel García Márquez"
        libros_autor = buscar_libros_por_autor(conexion, nombre_autor)
        print(f"Libros de {nombre_autor}:")
        for titulo, anio in libros_autor:
            print(f"- {titulo} ({anio})")

        print("\n--- Actualización de un libro ---")
        actualizar_libro(conexion, 1, nuevo_titulo="Cien años de soledad (Edición especial)")
        print("Libro actualizado. Nueva información:")
        consultar_libros(conexion)

        print("\n--- Eliminación de un libro ---")
        eliminar_libro(conexion, 6)  # Elimina "El Aleph"
        print("Libro eliminado. Lista actualizada:")
        consultar_libros(conexion)

        print("\n--- Demostración de transacción ---")
        ejemplo_transaccion(conexion)

    except sqlite3.Error as e:
        print(f"Error de SQLite: {e}")
    finally:
        if conexion:
            conexion.close()
            print("\nConexión cerrada.")
