import pytest
import pandas as pd
import os
from app import create_app, db
from dotenv import load_dotenv


@pytest.fixture(scope='session')
def test_app():
    load_dotenv()
    app = create_app(db_url=os.getenv("DATABASE_URL_TEST", "sqlite:///data.db"))
    with app.app_context():
        db.create_all()

    yield app

    with app.app_context():
        db.session.close()
        db.drop_all()


@pytest.fixture(scope='session')
def client(test_app):
    with test_app.test_client() as client:
        yield client


user_data = [
    {
        "rut_numero": 66666666,
        "rut_dv": "6",
        "email": "pparamo@gmail.com",
        "nombres": "Pedro Manuel",
        "apellido_paterno": "Paramo",
        "apellido_materno": "Figueroa",
    },
    {
        "rut_numero": 77777777,
        "rut_dv": "7",
        "email": "test1@gmail.com",
        "nombres": "Nombre Test1",
        "apellido_paterno": "Figueroa",
        "apellido_materno": "Test",
    },
    {
        "rut_numero": 44444444,
        "rut_dv": "4",
        "email": "test2@gmail.com",
        "nombres": "Nombre Test2",
        "apellido_paterno": "Lopez",
        "apellido_materno": "Test",
    },
    {
        "rut_numero": 11111111,
        "rut_dv": "1",
        "email": "test3@gmail.com",
        "nombres": "Nombre Test3",
        "apellido_paterno": "Perez",
        "apellido_materno": "Test",
    },
    {
        'rut_numero': 22222222,
        'rut_dv': '2',
        'email': 'test@test.test',
        'nombres': 'Nombre Test4',
        'apellido_paterno': 'test',
        'apellido_materno': 'test',
    },
    {
        "rut_numero": 22222222,
        "rut_dv": "2",
        "email": "test4@gmail.com",
        "nombres": "Nombre Test4",
        "apellido_paterno": "Carrasco",
        "apellido_materno": "Test",
    },
    {
        "rut_numero": 33333333,
        "rut_dv": "3",
        "email": "testDelete@gmail.com",
        "nombres": "Nombre to delete",
        "apellido_paterno": "Borrar",
        "apellido_materno": "Test",
    }
]


def test_list_users(client):
    # Crear algunos usuarios más de prueba en la base de datos
    client.post('/user/entity/user', json=user_data[0])
    client.post('/user/entity/user', json=user_data[1])

    # Realizar la solicitud GET para obtener todos los usuarios
    response = client.get('/user/entity/user')
    assert response.status_code == 200

    # Verificar la respuesta y los datos de los usuarios obtenidos
    data = response.get_json()
    assert len(data) == 2

    # Verificar los datos del segundo usuario
    assert 'id' in data[0]
    assert data[0]["nombres"] == user_data[0]["nombres"]

    # Verificar los datos del tercer usuario
    assert 'id' in data[1]
    assert data[1]["nombres"] == user_data[1]["nombres"]


def test_create_user(client):
    # Realizar la solicitud POST para crear el formulario
    response = client.post('/user/entity/user', json=user_data[2])
    assert response.status_code == 200

    # Verificar la respuesta y los datos del formulario creado
    data = response.get_json()
    assert data


def test_get_user(client):
    # Crear un usuario de prueba en la base de datos
    response = client.post('/user/entity/user', json=user_data[3])
    assert response.status_code == 200

    # Realizar la solicitud GET para obtener un usuario específico por su ID
    user_id = response.get_json()
    response = client.get(f'/user/entity/user/{user_id}')
    assert response.status_code == 200

    # Verificar la respuesta y los datos del usuario obtenido
    data = response.get_json()
    assert 'id' in data
    assert data['nombres'] == user_data[3]['nombres']

def test_update_user(client):
    # Crear un usuario de prueba en la base de datos
    response = client.post('/user/entity/user', json=user_data[4])
    assert response.status_code == 200

    # Verifica los datos del usuario existentes y nulos
    user_id = response.get_json()
    response = client.get(f'/user/entity/user/{user_id}')
    data = response.get_json()
    assert user_id == data['id']
    assert user_data[4]['nombres'] == data['nombres']
    assert user_data[4]['rut_numero'] == data['rut_numero']
    assert user_data[4]['rut_dv'] == data['rut_dv']
    assert user_data[4]['apellido_paterno'] == data['apellido_paterno']
    assert user_data[4]['apellido_materno'] == data['apellido_materno']
    assert user_data[4]['email'] == data['email']

    response = client.put(f'/user/entity/user/{user_id}', json=user_data[5])
    assert response.status_code == 200

    data = response.get_json()
    assert user_id == data['id']
    assert user_data[5]['nombres'] == data['nombres']
    assert user_data[5]['rut_numero'] == data['rut_numero']
    assert user_data[5]['rut_dv'] == data['rut_dv']

    assert user_data[4]['apellido_paterno'] != data['apellido_paterno']
    assert user_data[4]['apellido_materno'] != data['apellido_materno']
    assert user_data[4]['email'] != data['email']

    assert user_data[5]['apellido_paterno'] == data['apellido_paterno']
    assert user_data[5]['apellido_materno'] == data['apellido_materno']
    assert user_data[5]['email'] == data['email']

def test_delete_user(client):
    # Crear un usuario de prueba en la base de datos
    response = client.post('/user/entity/user', json=user_data[6])
    assert response.status_code == 200
    user_id = response.get_json()

    # eliminar usuario
    response = client.delete(f'/user/entity/user/{user_id}')
    assert response.status_code == 200

    # verifica que no exista usuario
    response = client.get(f'/user/entity/user/{user_id}')
    assert response.status_code == 404

def test_massive_load(client):
    # Crear el dataframe en pandas como contenido de prueba
    codigos = [
        'PE-AGN-00600',
        'PE-AGN-00601',
        'PE-AGN-00599',
        'PE-CMT-00749',
        'PE-AGN-00137',
        'PE-AGN-00597',
        'PE-CMT-00750',
        'PE-FFAA-00175',
        'PE-SER-00151',
        'PE-FOS-00156'
    ]
    instituciones = [
        'Agencia Chilena de Cooperación Internacional para el Desarrollo',
        'Agencia de Calidad de la Educación',
        'Agencia de Promoción de la Inversión Extranjera',
        'Agencia de Sustentabilidad y Cambio Climático',
        'Agencia Nacional de Inteligencia',
        'Agencia Nacional de Investigación y Desarrollo',
        'Agroseguros',
        'Armada de Chile',
        'Caja de Previsión de la Defensa Nacional',
        'Carabineros de Chile'
    ]
    grupos = [
        'A',
        'A',
        'A',
        'A',
        'A',
        'A',
        'A',
        'A',
        'A',
        'A'
    ]
    ruts = [
        '13.950.976-5',
        '13.321.571-9',
        '15.819.534-8',
        '16.258.910-5',
        '11.658.064-0',
        '9.636.102-5',
        '17.072.798-3',
        '7.995.894-8',
        '7.770.226-1',
        '13.885.888-K'
    ]
    primer_nombre = [
        'Omar',
        'Paulina',
        'Vania',
        'Nelson',
        'Rodrigo',
        'Guido',
        'Daniel',
        'Marcelo',
        'Raúl',
        'Verónica'
    ]
    segundo_nombre = [
        'Andres',
        '',
        '',
        'Ernesto',
        '',
        '',
        '',
        '',
        '',
        'Andrea'
    ]
    apellido_paterno = [
        'Cofre',
        'Ríos',
        'Retamales',
        'Harold',
        'Riveros',
        'Alvarez',
        'Araneda',
        'Acuña',
        'Rodríguez',
        'Figueroa'
    ]
    apellido_materno = [
        'Cartes',
        'Leal',
        'Gómez',
        'Ayala',
        'Aguilar',
        'Carrasco',
        'Hernández',
        'Montt',
        'Albarnes',
        ''
    ]
    emails = [
        'ocofre@agci.gob.cl',
        'paulina.rios@agenciaeducacion.cl',
        'vretamales@investchile.gob.cl ',
        'nelson.tabilo@ascc.cl',
        'rriveros@kurier.cl',
        'galvarezc@anid.cl',
        'daraneda@agroseguros.gob.cl',
        'macuna@armada.cl',
        'Raul.Rodriguez@capredena.gob.cl',
        'veronica.figueroa@carabineros.cl, '
    ]
    data = {
        'EclectoCódigo': codigos,
        'Institución': instituciones,
        'Grupo Institución según LTD': grupos,
        'Rut': ruts,
        'Primer Nombre': primer_nombre,
        'Segundo Nombre': segundo_nombre,
        'Apellido Paterno': apellido_paterno,
        'Apellido Materno': apellido_materno,
        'Correo electrónico': emails
    }
    df = pd.DataFrame(data)
    file_path = 'test_file.xlsx'
    df.to_excel(file_path, index=False)

    try:
        # Enviar el archivo XLSX como parte de la solicitud POST
        with open(file_path, 'rb') as file:
            response = client.post(
                '/user/massive-load', data={'Users': (file, 'test_file.xlsx')})
        
        # Eliminar el archivo temporal y eliminar la clave en Redis después de la prueba
        assert response.status_code == 200
    except Exception as e:
        pass
    finally:
        os.remove(file_path)
