import logging, requests
import hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
#import ed25519


class GestorCodigos(object):

    response = None
    def __init__(self,endpoint: str,priv_key: str,id = 'cpat'):
        """
        endpoint: URL del servicio
        priv_key: valor en formato string hexadecimal
        id: Idneotificador del sistema
        """
        self._endpoint_base = endpoint
        self._endpoint = endpoint
        self._priv_key = bytes.fromhex(priv_key)
        self._id = id

    def sign_body(self,data: str) -> str:
        """
        data: Dato a encriptar
        """
        """
        logging.info(data)
        signing_key = ed25519.SigningKey(self._priv_key)
        m = hashlib.sha256()
        m.update(data.encode('utf-8'))
        signature = signing_key.sign(m.digest())
        logging.debug(signature.hex())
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
    
    def pull_nuevo_codigo(self,data):
        headers = self.__create_header(data)
        return self.__send(headers,data)
    
    def __create_header(self,body):
        return {
            "x-dgd-id": self._id,
            "x-dgd-validator": self.sign_body(body)
        }

    def __send(self, headers, body):
        try:
            logging.info(f'URL: {self._endpoint}')
            response = requests.post(self._endpoint, headers=headers, data=body, timeout=10)
            status = response.status_code

            try:
                data = response.json()
                data["status"] = status
                return data, True
            except Exception as ex:
                logging.warning(f'Respuesta no parseable del codificador ({status}): {response.text[:500]}')
                if status == 200:
                    return {"mensaje": "Error en el parseo", "status": 200}, False
                elif status == 409:
                    return {"mensaje": "Error en el parseo", "status": 409}, False
                else:
                    logging.exception(f'Error en el parseo: {str(ex)}')
                    return {"mensaje": "Error en el parseo no controlado", "status": status}, False
        except Exception as e:
            logging.exception(f'Error al integrar con codificador: {str(e)}')
            return {"mensaje": "Error al integrar con codificador", "status": 500}, False

    def set_url(self, url: str):
        self._endpoint = self._endpoint_base + url

    def consultar_codigo(self, codigo: str):
        """
        Consulta un código ya registrado en el codificador (GET público /codigos/<codificacion>/<codigo>)
        codigo: código del registro, ej: TR-SUB00053-00052
        Retorna el dict del código o None si no existe o falla la consulta
        """
        base, _, resto = self._endpoint_base.partition('/admin/codificacion/')
        url = f'{base}/codigos/{resto.split("/")[0]}/{codigo}'
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            codigos = response.json().get('codigos') or []
        except Exception as e:
            logging.exception(f'Error al consultar codigo {codigo} en codificador: {str(e)}')
            return None
        return next((c for c in codigos if c.get('codigo') == codigo), None)