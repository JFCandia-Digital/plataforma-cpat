import csv
from alembic import op
from pypika import PostgreSQLQuery as Query
from pypika import Table as _Table

def correct_bool(data,field):
    for item in data:
        item[field] = 1 if item[field]== 'true' else 0 
    return data 

def load_data(filename):   
    with open(filename, 'r',encoding='utf-8-sig') as csvfile:
        reader = csv.DictReader(csvfile)
        data = [ row for row in reader ]
        return data

def normalize_null(data,fields):

    for item in data :
        for key,value in item.items():
            if key in fields:
                item[key] = None

    return data

def normaliza_value_null(data):

    for item in data:
        for key, value in item.items():
            if value == 'NULL':
                item[key] = None

    return data

def load_data_from_csv(filename,table,target_schema, nulls = None):
    '''
    Útil para tablas que no tienen PK.
    '''

    data = load_data(filename)
     
    for row in data:  
        normalize_numnber_to_null(row,nulls)
        query = Query.into(_Table(table,schema=target_schema))
        query = query.columns( list(row.keys()))
        query = query.insert( list(row.values()))
        op.execute(query.get_sql())

def normalize_numnber_to_null(row,lista_campos):
    """
    Se puede utilzar esta funcion para rellenar de nulls 
    """
    if lista_campos is None:
        return row

    for column in row.keys():
        if column in lista_campos and row[column] == '':
            row[column] = None

    return row

def copy_data(from_table,to_table, fields,target_schema):
    """

    """
    query = Query.into(_Table(f"{to_table}",schema=target_schema)) \
            .columns(fields) \
            .from_(_Table(f"{from_table}",schema=target_schema))
    for f in fields:
        query = query.select(f)
    
    op.execute(query.get_sql() )

def upsert_from(filename :str ,table: str,target_schema: str,key: str, fill_null_cols = []):
    """
    filename: Nombre y path del archivo csv a cargar. Debe tener los encabezados
    table: tabla de destino
    target_schema: Nombre del esquema de la base de datos.
    key: Clave principal por la cual se hará un update en caso de que existe.
    fill_null_cols: Columnas que se llenaran con nulls en caso de no tener valor. 
                    Util especialmente con columnas numericas
    """
    data = load_data(filename)
    preguntas = _Table(table,schema=target_schema)
    for row in data:  
        normalize_numnber_to_null(row,fill_null_cols)
        query = Query.into(preguntas)
        query = query.columns( list(row.keys()))
        query = query.insert( list(row.values()))
        query = query.on_conflict(key)

        for field in row.keys():
            if field == key:
                continue
            query = query.do_update(field, row[field])
            
        op.execute(query.get_sql())
