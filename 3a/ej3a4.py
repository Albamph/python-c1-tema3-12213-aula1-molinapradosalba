"""
Enunciado:
En este ejercicio aprenderás a utilizar MongoDB con Python para trabajar
con bases de datos NoSQL. MongoDB es una base de datos orientada a documentos que
almacena datos en formato similar a JSON (BSON).

Tareas:
1. Conectar a una base de datos MongoDB
2. Crear colecciones (equivalentes a tablas en SQL)
3. Insertar, actualizar, consultar y eliminar documentos
4. Manejar transacciones y errores

Este ejercicio se enfoca en las operaciones básicas de MongoDB desde Python utilizando PyMongo.
"""

import subprocess
import time
import os
import sys
from typing import List, Tuple, Optional

import pymongo
from bson.objectid import ObjectId

# Configuración de MongoDB (la debes obtener de "docker-compose.yml"):
# - ports "27017:27017"            -> el port de l'ordinador és el 27017
# - MONGO_INITDB_ROOT_USERNAME     -> usuari
# - MONGO_INITDB_ROOT_PASSWORD     -> contrasenya
# - el contenidor s'executa al nostre ordinador -> localhost
DB_NAME = "biblioteca"
MONGODB_PORT = 27017
MONGODB_HOST = "localhost"
MONGODB_USERNAME = "testuser"
MONGODB_PASSWORD = "testpass"


def verificar_docker_instalado() -> bool:
    """
    Verifica si Docker está instalado en el sistema y el usuario tiene permisos
    """
    try:
        # Verificar si docker está instalado
        result = subprocess.run(["docker", "--version"],
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                text=True)
        if result.returncode != 0:
            return False

        # Verificar si docker-compose está instalado
        result = subprocess.run(["docker", "compose", "version"],
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                text=True)
        if result.returncode != 0:
            return False

        # Verificar permisos de Docker
        result = subprocess.run(["docker", "ps"],
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False


def iniciar_mongodb_docker() -> bool:
    """
    Inicia MongoDB usando Docker Compose
    """
    try:
        # Obtener la ruta al directorio actual donde está el docker-compose.yml
        current_dir = os.path.dirname(os.path.abspath(__file__))

        # Detener cualquier contenedor previo
        subprocess.run(
            ["docker", "compose", "down"],
            cwd=current_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True
        )

        # Iniciar MongoDB con docker-compose
        result = subprocess.run(
            ["docker", "compose", "up", "-d"],
            cwd=current_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        if result.returncode != 0:
            print(f"Error al iniciar MongoDB: {result.stderr}")
            return False

        # Dar tiempo para que MongoDB se inicie completamente
        time.sleep(5)
        return True

    except subprocess.CalledProcessError as e:
        print(f"Error al ejecutar Docker Compose: {e}")
        return False
    except Exception as e:
        print(f"Error inesperado: {e}")
        return False


def detener_mongodb_docker() -> None:
    """
    Detiene el contenedor de MongoDB
    """
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        subprocess.run(
            ["docker", "compose", "down"],
            cwd=current_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True
        )
    except Exception as e:
        print(f"Error al detener MongoDB: {e}")


def a_object_id(valor):
    """
    Función auxiliar: convierte un ID en texto a ObjectId.
    Si ya es un ObjectId, lo devuelve tal cual.
    """
    if isinstance(valor, ObjectId):
        return valor
    return ObjectId(valor)


def crear_conexion() -> pymongo.database.Database:
    """
    Crea y devuelve una conexión a la base de datos MongoDB
    """
    # MongoClient es connecta al servidor de MongoDB (el del contenidor)
    cliente = pymongo.MongoClient(
        host=MONGODB_HOST,
        port=MONGODB_PORT,
        username=MONGODB_USERNAME,
        password=MONGODB_PASSWORD,
        serverSelectionTimeoutMS=5000  # no esperem més de 5 segons
    )
    # "ping" comprova que el servidor respon (si no, salta un error)
    cliente.admin.command("ping")
    # Retornem la base de dades "biblioteca" (es crea sola en desar-hi dades)
    return cliente[DB_NAME]


def crear_colecciones(db: pymongo.database.Database) -> None:
    """
    Crea las colecciones necesarias para la biblioteca.
    En MongoDB, no es necesario definir el esquema de antemano,
    pero podemos crear índices para optimizar el rendimiento.
    """
    existentes = db.list_collection_names()

    # 1. Col·lecció d'autors amb índex per nom
    #    (només la creem si no existeix: si no, MongoDB donaria error)
    if "autores" not in existentes:
        db.create_collection("autores")
    db.autores.create_index("nombre")

    # 2. Col·lecció de llibres amb índexs per autor i per títol
    if "libros" not in existentes:
        db.create_collection("libros")
    db.libros.create_index("autor_id")
    db.libros.create_index("titulo")


def insertar_autores(db: pymongo.database.Database, autores: List[Tuple[str]]) -> List[str]:
    """
    Inserta varios autores en la colección 'autores'
    """
    # 1. Cada tupla ("nombre",) es converteix en un document {"nombre": ...}
    documentos = [{"nombre": autor[0]} for autor in autores]
    # 2. insert_many els insereix tots de cop
    resultado = db.autores.insert_many(documentos)
    # 3. MongoDB crea un _id (ObjectId) per a cada document; el passem a text
    return [str(id_insertado) for id_insertado in resultado.inserted_ids]


def insertar_libros(db: pymongo.database.Database, libros: List[Tuple[str, int, str]]) -> List[str]:
    """
    Inserta varios libros en la colección 'libros'
    """
    # 1. Cada tupla (titulo, anio, autor_id) es converteix en un document.
    #    Desem autor_id com a ObjectId perquè coincideixi amb el _id de l'autor
    documentos = [
        {"titulo": titulo, "anio": anio, "autor_id": a_object_id(autor_id)}
        for titulo, anio, autor_id in libros
    ]
    # 2. Inserim els documents
    resultado = db.libros.insert_many(documentos)
    # 3. Retornem els IDs com a text
    return [str(id_insertado) for id_insertado in resultado.inserted_ids]


def consultar_libros(db: pymongo.database.Database) -> None:
    """
    Consulta todos los libros y muestra título, año y nombre del autor
    """
    # 1. Agregació: és una "cadena de passos" que s'aplica als documents
    pipeline = [
        # $lookup fa de JOIN: per a cada llibre, busca a "autores" el document
        # amb _id igual a l'autor_id del llibre i el posa a la llista "autor"
        {"$lookup": {
            "from": "autores",
            "localField": "autor_id",
            "foreignField": "_id",
            "as": "autor"
        }},
        # $unwind treu l'autor de la llista (passa de [ {...} ] a {...})
        {"$unwind": "$autor"},
        # Ordenem per ordre d'inserció
        {"$sort": {"_id": 1}}
    ]
    # 2. Mostrem els resultats
    for libro in db.libros.aggregate(pipeline):
        print(f"{libro['titulo']} ({libro['anio']}) - {libro['autor']['nombre']}")


def buscar_libros_por_autor(db: pymongo.database.Database, nombre_autor: str) -> List[Tuple[str, int]]:
    """
    Busca libros por el nombre del autor
    """
    # 1. Primer busquem l'autor pel nom
    autor = db.autores.find_one({"nombre": nombre_autor})
    if autor is None:
        return []

    # Després busquem tots els llibres que tenen el _id d'aquest autor
    libros = db.libros.find({"autor_id": autor["_id"]})

    # 2. Convertim cada document en una tupla (titulo, anio)
    return [(libro["titulo"], libro["anio"]) for libro in libros]


def actualizar_libro(
        db: pymongo.database.Database,
        id_libro: str,
        nuevo_titulo: Optional[str] = None,
        nuevo_anio: Optional[int] = None
) -> bool:
    """
    Actualiza la información de un libro existente
    """
    # 1. Diccionari amb només els camps que s'han de canviar
    cambios = {}
    if nuevo_titulo is not None:
        cambios["titulo"] = nuevo_titulo
    if nuevo_anio is not None:
        cambios["anio"] = nuevo_anio

    if not cambios:
        return False

    # 2. update_one: busca el llibre pel _id i amb $set canvia només aquests camps
    resultado = db.libros.update_one(
        {"_id": a_object_id(id_libro)},
        {"$set": cambios}
    )
    # matched_count diu quants documents ha trobat (0 si l'id no existeix)
    return resultado.matched_count > 0


def eliminar_libro(
        db: pymongo.database.Database,
        id_libro: str
) -> bool:
    """
    Elimina un libro por su ID
    """
    resultado = db.libros.delete_one({"_id": a_object_id(id_libro)})
    # deleted_count diu quants documents s'han esborrat
    return resultado.deleted_count > 0


def ejemplo_transaccion(db: pymongo.database.Database) -> bool:
    """
    Demuestra el uso de operaciones agrupadas
    """
    autor_id = None
    try:
        # 1. Inserim un autor nou
        autor_id = insertar_autores(db, [("Julio Cortázar",)])[0]

        # 2. Inserim dos llibres d'aquest autor
        insertar_libros(db, [
            ("Rayuela", 1963, autor_id),
            ("Bestiario", 1951, autor_id)
        ])
        print("Operaciones agrupadas completadas correctamente")
        return True

    except Exception as e:
        # Si alguna cosa falla, intentem desfer el que s'havia fet a mitges
        print(f"Error en las operaciones agrupadas: {e}")
        if autor_id is not None:
            db.libros.delete_many({"autor_id": a_object_id(autor_id)})
            db.autores.delete_one({"_id": a_object_id(autor_id)})
        return False


if __name__ == "__main__":
    mongodb_proceso = None
    db = None

    try:
        # Verificar si Docker está instalado
        if not verificar_docker_instalado():
            print("Error: Docker no está instalado o no está disponible en el PATH.")
            print("Por favor, instala Docker y asegúrate de que esté en tu PATH.")
            sys.exit(1)

        # Iniciar MongoDB usando Docker
        print("Iniciando MongoDB con Docker...")
        if not iniciar_mongodb_docker():
            print("No se pudo iniciar MongoDB. Asegúrate de tener los permisos necesarios.")
            sys.exit(1)

        # Apuntem que l'hem engegat nosaltres, per aturar-lo al final
        mongodb_proceso = True
        print("MongoDB iniciado correctamente.")

        # Crear una conexión
        print("Conectando a MongoDB...")
        db = crear_conexion()
        print("Conexión establecida correctamente.")

        # Comencem amb les col·leccions buides
        db.autores.drop()
        db.libros.drop()

        print("Creando colecciones...")
        crear_colecciones(db)

        # Insertar autores
        autores = [
            ("Gabriel García Márquez",),
            ("Isabel Allende",),
            ("Jorge Luis Borges",)
        ]
        autor_ids = insertar_autores(db, autores)
        print("Autores insertados correctamente")

        # Insertar libros (amb els _id reals dels autors)
        libros = [
            ("Cien años de soledad", 1967, autor_ids[0]),
            ("El amor en los tiempos del cólera", 1985, autor_ids[0]),
            ("La casa de los espíritus", 1982, autor_ids[1]),
            ("Paula", 1994, autor_ids[1]),
            ("Ficciones", 1944, autor_ids[2]),
            ("El Aleph", 1949, autor_ids[2])
        ]
        libro_ids = insertar_libros(db, libros)
        print("Libros insertados correctamente")

        print("\n--- Lista de todos los libros con sus autores ---")
        consultar_libros(db)

        print("\n--- Búsqueda de libros por autor ---")
        nombre_autor = "Gabriel García Márquez"
        print(f"Libros de {nombre_autor}:")
        for titulo, anio in buscar_libros_por_autor(db, nombre_autor):
            print(f"- {titulo} ({anio})")

        print("\n--- Actualización de un libro ---")
        actualizar_libro(db, libro_ids[0], nuevo_titulo="Cien años de soledad (Edición especial)")
        consultar_libros(db)

        print("\n--- Eliminación de un libro ---")
        eliminar_libro(db, libro_ids[5])  # Elimina "El Aleph"
        consultar_libros(db)

        print("\n--- Demostración de operaciones agrupadas ---")
        ejemplo_transaccion(db)
        consultar_libros(db)

    except Exception as e:
        print(f"Error: {e}")
    finally:
        # Cerrar la conexión a MongoDB
        if db is not None:
            db.client.close()
            print("\nConexión a MongoDB cerrada.")

        # Detener el proceso de MongoDB si lo iniciamos nosotros
        if mongodb_proceso:
            print("Deteniendo MongoDB...")
            detener_mongodb_docker()

            print("MongoDB detenido correctamente.")
