"""
Enunciado:
En este ejercicio aprenderás a trabajar con bases de datos SQLite existentes.
Aprenderás a:
1. Conectar a una base de datos SQLite existente
2. Convertir datos de SQLite a formatos compatibles con JSON
3. Extraer datos de SQLite a pandas DataFrame

El archivo ventas_comerciales.db contiene datos de ventas con tablas relacionadas
que incluyen productos, vendedores, regiones y ventas. Debes analizar estos datos
usando diferentes técnicas.
"""

import sqlite3
import pandas as pd
import os
from typing import List, Dict, Any

# Ruta a la base de datos SQLite
DB_PATH = os.path.join(os.path.dirname(__file__), 'ventas_comerciales.db')


def obtener_tablas(conexion: sqlite3.Connection) -> List[str]:
    """
    Función auxiliar: devuelve los nombres de las tablas de la base de datos

    Args:
        conexion (sqlite3.Connection): Conexión a la base de datos SQLite

    Returns:
        List[str]: Lista con el nombre de cada tabla
    """
    cursor = conexion.cursor()
    # sqlite_master és la taula "índex" on SQLite apunta totes les taules.
    # Descartem les taules internes de SQLite (les que comencen per sqlite_)
    cursor.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    return [fila[0] for fila in cursor.fetchall()]


def conectar_bd() -> sqlite3.Connection:
    """
    Conecta a una base de datos SQLite existente

    Returns:
        sqlite3.Connection: Objeto de conexión a la base de datos SQLite
    """
    # 1. Comprovem que el fitxer existeix. Si no, sqlite3.connect en crearia
    #    un de buit sense avisar, i després no trobaríem cap taula
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"No se encuentra la base de datos: {DB_PATH}")

    # 2. Ens connectem a la base de dades
    conexion = sqlite3.connect(DB_PATH)

    # 3. Amb sqlite3.Row cada fila es pot llegir pel nom de la columna
    #    (fila["nombre"]) i també per posició (fila[0]), com una tupla
    conexion.row_factory = sqlite3.Row

    # 4. Retornem la connexió
    return conexion


def convertir_a_json(conexion: sqlite3.Connection) -> Dict[str, List[Dict[str, Any]]]:
    """
    Convierte los datos de la base de datos en un objeto compatible con JSON

    Args:
        conexion (sqlite3.Connection): Conexión a la base de datos SQLite

    Returns:
        Dict[str, List[Dict[str, Any]]]: Diccionario con todas las tablas y sus registros
        en formato JSON-serializable
    """
    # 1. Diccionari buit per al resultat
    resultado = {}
    cursor = conexion.cursor()

    # 2. Recorrem totes les taules
    for tabla in obtener_tablas(conexion):
        # a. Llegim totes les files de la taula
        #    (el nom de la taula ve de sqlite_master, no de l'usuari, per això
        #    el podem posar dins del text; els ? només serveixen per a valors)
        cursor.execute(f"SELECT * FROM {tabla}")
        # b. Noms de les columnes: cursor.description en té un per columna
        columnas = [descripcion[0] for descripcion in cursor.description]
        # c. Cada fila es converteix en un diccionari {columna: valor}
        registros = [dict(zip(columnas, fila)) for fila in cursor.fetchall()]
        # d. Guardem la llista de diccionaris amb el nom de la taula
        resultado[tabla] = registros

    # 3. Retornem el diccionari complet
    return resultado


def convertir_a_dataframes(conexion: sqlite3.Connection) -> Dict[str, pd.DataFrame]:
    """
    Extrae los datos de la base de datos a DataFrames de pandas

    Args:
        conexion (sqlite3.Connection): Conexión a la base de datos SQLite

    Returns:
        Dict[str, pd.DataFrame]: Diccionario con DataFrames para cada tabla y para
        consultas combinadas relevantes
    """
    # 1. Diccionari buit per als DataFrames
    dataframes = {}

    # 2-3. Un DataFrame per a cada taula amb pd.read_sql_query
    for tabla in obtener_tablas(conexion):
        dataframes[tabla] = pd.read_sql_query(f"SELECT * FROM {tabla}", conexion)

    # 4. Consultes amb JOIN per unir taules relacionades.
    #    Fem servir AS per posar noms diferents a les columnes que es diuen
    #    igual a les dues taules (per exemple, "nombre")

    # Vendes amb la informació del producte (i l'import de cada venda)
    dataframes["ventas_productos"] = pd.read_sql_query("""
        SELECT ventas.id, ventas.fecha, ventas.vendedor_id, ventas.producto_id,
               ventas.cantidad,
               productos.nombre AS producto, productos.categoria,
               productos.precio_unitario,
               ventas.cantidad * productos.precio_unitario AS importe
        FROM ventas
        JOIN productos ON ventas.producto_id = productos.id
    """, conexion)

    # Vendes amb la informació del venedor
    dataframes["ventas_vendedores"] = pd.read_sql_query("""
        SELECT ventas.id, ventas.fecha, ventas.vendedor_id, ventas.producto_id,
               ventas.cantidad,
               vendedores.nombre AS vendedor_nombre,
               vendedores.apellido AS vendedor_apellido,
               vendedores.region_id
        FROM ventas
        JOIN vendedores ON ventas.vendedor_id = vendedores.id
    """, conexion)

    # Venedors amb la seva regió
    dataframes["vendedores_regiones"] = pd.read_sql_query("""
        SELECT vendedores.id, vendedores.nombre, vendedores.apellido,
               vendedores.fecha_contratacion, vendedores.region_id,
               regiones.nombre AS region, regiones.pais
        FROM vendedores
        JOIN regiones ON vendedores.region_id = regiones.id
    """, conexion)

    # 5. Retornem el diccionari amb tots els DataFrames
    return dataframes


if __name__ == "__main__":
    try:
        # Conectar a la base de datos existente
        print("Conectando a la base de datos...")
        conexion = conectar_bd()
        print("Conexión establecida correctamente.")

        # Verificar la conexión mostrando las tablas disponibles
        cursor = conexion.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tablas = cursor.fetchall()
        print(f"\nTablas en la base de datos: {[t[0] for t in tablas]}")

        # Conversión a JSON
        print("\n--- Convertir datos a formato JSON ---")
        datos_json = convertir_a_json(conexion)
        print("Estructura JSON (ejemplo de una tabla):")
        if datos_json:
            # Muestra un ejemplo de la primera tabla encontrada
            primera_tabla = list(datos_json.keys())[0]
            print(f"Tabla: {primera_tabla}")
            if datos_json[primera_tabla]:
                print(f"Primer registro: {datos_json[primera_tabla][0]}")

            # Opcional: guardar los datos en un archivo JSON
            # ruta_json = os.path.join(os.path.dirname(__file__), 'ventas_comerciales.json')
            # with open(ruta_json, 'w', encoding='utf-8') as f:
            #     json.dump(datos_json, f, ensure_ascii=False, indent=2)
            # print(f"Datos guardados en {ruta_json}")

        # Conversión a DataFrames de pandas
        print("\n--- Convertir datos a DataFrames de pandas ---")
        dataframes = convertir_a_dataframes(conexion)
        if dataframes:
            print(f"Se han creado {len(dataframes)} DataFrames:")
            for nombre, df in dataframes.items():
                print(f"- {nombre}: {len(df)} filas x {len(df.columns)} columnas")
                print(f"  Columnas: {', '.join(df.columns.tolist())}")
                print(f"  Vista previa:\n{df.head(2)}\n")

    except sqlite3.Error as e:
        print(f"Error de SQLite: {e}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'conexion' in locals() and conexion:
            conexion.close()
            print("\nConexión cerrada.")
