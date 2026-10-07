import logging
import requests
import hashlib
#import ed25519
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

logger = logging.getLogger(__name__)


"""
Nueva version de procesamiento de etiquetas
"""

def procesar_preguntas(data):

    logger.info('Ingresando a procesar_preguntas()')

    map_level = { 1 : 1 }
    map_etiqueta = {}
    for seccion in data['preguntas']: #Se recorre cada sección. (Implica que el arreglo esta ordenado orden)
        """
        {'seccion': [list] }
        """
        #Desde el map, extraer solo el valor
        try:
            preguntas = list(seccion.values())
            for pregunta in preguntas[0]:
                id_padre = pregunta['id_pregunta_padre']
                if id_padre == 23 and pregunta['id_pregunta'] != 24:
                    # La pregunta 24 sí tratarla como hija de la 23,
                    # el resto no a efectos practicos
                    id_padre = 0
                pregunta.update({ "n_child" : 0 })
                map_etiqueta.update({ pregunta['id_pregunta'] : pregunta } )
                if pregunta['id_pregunta'] in [1]:
                    pregunta["etiqueta_pregunta"] = 0
                elif id_padre in [0,None,'']: #L1
                    pregunta["etiqueta_pregunta"] = str(map_level[1])
                    map_level[1] += 1
                else:
                    # Recuperar la secuencia del padre
                    father = map_etiqueta[id_padre]
                    father['n_child'] = father['n_child'] + 1 # Agrega uno al contador de hijos
                    n_left = father['etiqueta_pregunta']
                    n_rigth = father['n_child']
                    pregunta["etiqueta_pregunta"] = f"{n_left}.{n_rigth}"
                logger.debug(pregunta['etiqueta_pregunta'])
                logger.debug(f"id_pregunta: {pregunta['id_pregunta']}")

        except Exception:
            logger.exception('Error en el proceso')
        
    return data

class CodeGenerationException(Exception):
    pass

class IntegracionCodificador(object):
    response = None

    def __init__(self, endpoint: str, priv_key: str, id='cpat'):
        """
        endpoint: URL del servicio
        priv_key: valor en formato string hexadecimal
        id: Idneotificador del sistema
        """
        self._endpoint_base = endpoint
        self._endpoint = endpoint
        self._priv_key = bytes.fromhex(priv_key)
        self._id = id

    def sign_body(self, data: str) -> str:
        """
        data: Dato a encriptar
        """
        """
        signing_key = ed25519.SigningKey(self._priv_key)
        m = hashlib.sha256()
        m.update(data.encode('utf-8'))
        signature = signing_key.sign(m.digest())
        # print(signature.hex())
        """
        if isinstance(self._priv_key, str):
            raw_bytes = bytes.fromhex(self._priv_key)
            seed_bytes = raw_bytes[:32]
        else:
            seed_bytes = self._priv_key[:32]

        signing_key = Ed25519PrivateKey.from_private_bytes(seed_bytes)
        m = hashlib.sha256()
        m.update(data.encode('utf-8'))
        message_digest = m.digest()
        signature = signing_key.sign(message_digest)
        logging.debug(signature.hex())
        return signature.hex()

    def _prepare_response(self, data):
        return data

    def pull_nuevo_codigo(self, data):
        headers = self.__create_header(data)
        return self.__send(headers, data)

    def __create_header(self, body):
        return {
            "x-dgd-id": 'cpat',
            "x-dgd-validator": self.sign_body(body)
        }

    def __send(self, headers, body):

        response = None

        try:
            logging.info(f'URL: {self._endpoint}')
            response = requests.post(self._endpoint, headers=headers, data=body)
            if response.status_code == 200:
                try:
                    return self._prepare_response(response.json()), 200
                except Exception as ex:
                    logging.info(f'Error parsear a json: {str(ex)}')
                    return 'Error parsear a json', 500
            else:
                logging.info(response.status_code)
                logging.info(response.content)
                return response.content, response.status_code
        except Exception as e:
            logging.error(f'Error al integrar con PISEE: {str(e)}')
            if response is not None:
                logging.error(f'Contenido del response{response.content}')
                logging.error(f'Codigo de error: {response.status_code}')
                return response.content, response.status_code
            return f'error: {e}', 500
    def set_url(self, url: str):
        self._endpoint = self._endpoint_base + url