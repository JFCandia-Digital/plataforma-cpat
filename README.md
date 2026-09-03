# Catálogo de Procedimientos Administrativos y Tramitaciones

Uso de Flask para crear un servidor API de microservicios con documentación Swagger.

## Estructura

```bash
py
├── projects  # Each project (microservice) contains code for a service
│   ├── project1
│   │   ├── docker/ # Cada proyecto tiene sus docker files
│   │   ├── pyproject.toml  # Cada proyecto (microservice) tiene sus depedencias
│   │   ├── project1/ # Proyecto (microservice) codigo (Python modules) va aquí
│   │   │   ├── config # Configuracion de librerias cache, db, etc
│   │   │   ├── consumers #  No utilizado
│   │   │   ├── dto # Archivos dto aquí
│   │   │   ├── migrations # Utilizado en proyecto migraciones
│   │   │   ├── models # Models aquí
│   │   │   ├── routes # Endpoints go here
│   │   │   ├── seeds # No utilizado
│   │   │   ├── app.py # Punto de entrada de la app
│   │   ├── thunder-tests/  # No utilizado
│   │   └── tests/ No utilizado
│   └── project2...
├── libs  # Cada lib es un paquete python que puedes istalar usando poetry
│   ├── lib1
│   │   ├── pyproject.toml  # Cada lib especifica sus dependencias
│   │   ├── lib1/ # Codigo lib (Python modules) va aquí
│   │   └── tests/
│   └── lib2...
├── .dockerignore
├── .gitignore
├── create_db.sql # No utilizado
├── docker-compose.yml
├── README.md
```

## Generacion de nuevo proyecto

```bash
cd projects
poetry new {new project name}
cd {new project name}
```

## Generación de nuevas librerias

```bash
cd libs
poetry new {new lib name}
cd {new lib name}
```

## Instalar/agregar/Remover Dependencias

Dentro de las carpetas de microservicio ejecutar: (More info: https://python-poetry.org/docs/)

```bash
poetry install
poetry add {{dependency}}
poetry remove {{dependency}}
```

## Agregar lib a los microservicios

Dentro de la carpeta de microservicio ejecutar:

```bash
poetry add ../../libs/{project dependency lib module name}
```

## Abrir vscode con entorno poetry

Dentro de la carpeta de microservicios ejecutar:

```bash
poetry shell
code .
```

## Crear/Correr Migraciones

Dentro de la carpeta de microservicios: (More info: https://flask-migrate.readthedocs.io/en/latest/)

```bash
flask db init # init the migrations folter
flask db migrate # create the migrations based on model changes
flask db upgrade # Apply migration
```

## Run Seeders

Dentro de la carpeta de microservicios: (More info: https://github.com/diddi-/flask-seeder)

```bash
flask seed run
```

## Depurar microservicios

Dentro de un microservicio, necesitas crear un archivo launch.json dentro de .vscode

```JSON
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Remote Attach",
      "type": "python",
      "request": "attach",
      "connect": {
        "host": "localhost",
        "port": 5679
      },
      "pathMappings": [
        {
          "localRoot": "${workspaceFolder}",
          "remoteRoot": "/home/src/{{microservice_folder_name}}"
        }
      ],
      "justMyCode": true
    }
  ]
}

```

## Ejecutar todo el backend

En la raíz del proyecto, Ejecutar:

```bash
docker compose build
docker compose up
```


## Ejecutar todo el backend en modo desarrollo

Esto creará una base de datos PostgreSQL local. También aplicará las migraciones tras la creación y el inicio de los contenedores.

En la raíz del proyecto, Ejecutar:

```bash
docker compose -f docker-compose.dev.yml build
docker compose -f docker-compose.dev.yml up
```
