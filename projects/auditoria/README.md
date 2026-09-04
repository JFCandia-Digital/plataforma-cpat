# Instalación módulo de Auditoria
El siguiente repositorio, despliega el módulo de auditoría para la aplicación CPAT.


# Cambios en nuevo release (Change-log)

## 22-Diciembre-2023

Debido a que dentro de la aplicacion de CPAT, debe mantener estandares de seguridad, es requerido activar security headers. Para poder activarlos, es necesario que la comunicación entre los pods sea segura (vía HTTPS). Es por ello que se deben realizar las configuraciones que se describen a continuación.

### Requisitos previos:


1. Generar un certificado 

`Nota: Este paso debe realizarse una sola vez, ya que todos los contenedores pueden consultar el mismo certificado.`

**Se recomienda adquirir un certificado emitido por una Autoridad Certificadora (CA).**  De igual forma, para la comunicación interna se puede crear un certificado autofirmado. Para ello se deben seguir los siguientes pasos:

1.1  Crear un certificado autofirmado:

```
openssl req -x509 -newkey rsa:4096 -nodes -out cert.pem -keyout key.pem -days 1460
```

1.2  Completar los datos según corresponda:
* Se debe considerar que el FQDN es el dominio del balanceador de carga en este caso: `*.elb.us-east-1.amazonaws.com`

![Certificado](/img/generacion_certificado.png)

1.3 Se deben subir los archivos `cert.pem` y `key.pem` a un secreto dentro de Amazon EKS. Para ello ejecutar el siguiente comando. Las rutas y el namespace deben ser reemplazados según corresponda.

```
kubectl create secret generic certificate-cert-pem --from-file=./certificados/cert.pem --from-file=./certificados/key.pem -n cpat
```

### Configuración de variables y archivos

1. Configuración dentro del repositorio

- Archivo tpl-service/values.yaml: Contiene la ruta local del certificado.


### Configuración de balanceadores de carga

Los balanceadores de carga deben ser de tipo internal y deben exponerse en el puerto 443. Para ello dentro del archivo values.yaml se han modificado los puertos, quedando la configuración de la siguiente forma:

**tpl-service/values.yaml**

```
service:
 type: LoadBalancer
 port: 443
 targetPort: 8443
 annotations:
   app.kubernetes.io/managed-by: helm
   service.beta.kubernetes.io/aws-load-balancer-nlb-target-type: ip
   service.beta.kubernetes.io/aws-load-balancer-scheme: internal
   service.beta.kubernetes.io/aws-load-balancer-type: external
   helm.sh/resource-policy: keep
 additionalLabels:
   cpat.service: "auditoria"  
```

### Swagger file

En este punto debe añadirse https a la uri y añadir la opción de `tlsConfig`. Esta última es sólo requerida al utilizar certificados autofirmados, si se usa un certificado emitido por una CA esta opción debe ser eliminada.

```
       tlsConfig:
         insecureSkipVerification: true   
```

### Despliegue
1. Eliminar el VPC link asociado al repositorio, en este caso auditoria.
2. Eliminar el service de auditoria
3. Realizar despliegue del repositorio. En este punto se creará nuevamente el balanceador y el VPC link.
   
### Configuraciones de seguridad

- Con este nuevo realease, se ha habilitado una extensión de Flask, llamada Flask Talisman. Esta es utilizada para configurar encabezados de seguridad. `(https://pypi.org/project/talisman/)`.
- Todos los pods escuchan en el puerto 443.


## Prerequisitos

### Herramientas
* Para poder desplegar este módulo y realizar las configuraciones se tiene que instalar:
  
  * **AWS CLI**
    *  https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html
  * **eksctl**
    *  https://docs.aws.amazon.com/es_es/eks/latest/userguide/getting-started-eksctl.html

Además se debe solicitar al administrador credenciales de acceso para su uso en la AWS CLI (Access Keys y Secret Key). Estas credenciales deben tener acceso al servicio de Amazon EKS, IAM y S3.

### WorkFlow

* Antes de realizar el despliegue de este repositorio deben estar configurados los siguientes secretos o variables de ambiente según se detalla a continuación:
  
  * Secretos

    - **AWS_ACCESS_KEY_ID**: Access key ID de la cuenta AWS.
    - **AWS_SECRET_ACCESS_KEY**: Secret Access key de la cuenta de AWS.


  * Variables
  * 
    - **AWS_REGION**: Región donde se despliegan los recursos.
    - **CLUSTER_NAME**: Nombre del cluster para Amazon EKS creado en el ambiente.
    - **ENVIRONMENT**: Nombre del ambiente donde se desplegarán los recursos. Por ejemplo: dev, qa y prod.
    - **CORS_ORIGIN**: Dominio del sitio web, por ejemplo: https://cpat.devel.digital.gob.cl/. En el caso de que se desee permitir más de un dominio, debe utilizar el valor `*`, el cual es la configuración por defecto.
    - **SONAR_HOST_URL**: URL del servicio de Sonar, el cual es el responsable del análisis de código.

    Las variables a continuación se generan cuando se despliega Lambda Authorizer:

    - **AUTH_FUNCTION**: Nombre de la función de autorización (lambda authorizer) para el ambiente. La nomenclatura del valor corresponde a `cpat-lambda-authorizer-<environment>`
    - **AUTH_ROLE**: Nombre del rol para invocar a Lambda Authorizer para API Gateway de este módulo, el valor corresponde al formato `cpat-auth-invokation-role-<environment>`
    - **STAGE_NAME**: Versión del stage de API Gateway. Por defecto el valor es `v1`.

### Datos iniciales:
    
  * Para utilizar este módulo, se requiere tener instalada la base de datos y los datos iniciales.

### EKS - Config map

* cpat-common-config: Este config-map debe existir antes de que se despliegue el módulo de auditoria; Esto debido a que este módulo utiliza las variables DB_DATABASE, DB_HOST, DB_USER

### EKS - Secrets
* Es necesario tener tener desplegado un secreto llamado *cpat-secret-pass*.

# Consideraciones:

-  Este módulo utiliza la librería pytz de python para el manejo de la zona horario 'Chile/Continental', en caso de cambio de horario, debe ser actualizada en el archivo requirements.txt y luego volver a desplegar nuevamente el código con una nueva versión del contenedor.

```
# Library for precise timezone handling and conversions.
pytz==2023.3
```
