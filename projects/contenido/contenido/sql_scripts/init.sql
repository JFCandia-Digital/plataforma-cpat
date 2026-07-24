-- SELECT 'CREATE DATABASE cipa'
-- WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'cipa')\gexec


--create schema cpat;

CREATE TABLE cpat.documentos (
	id uuid not null PRIMARY KEY,
	creado_por integer not null default 1,
	doc_title varchar(100) not null,
	doc_description varchar(200) not null,
	document_type varchar(10) default 'pdf',
	document_location varchar(255),
    document_size_mb integer not null,
    publication_date timestamp without time zone not null, -- diferente a fecha_cracion
	fecha_creacion timestamp without time zone not null,
	fecha_actualizacion timestamp without time zone,
	modificado_por integer not null default 1
);


CREATE TABLE cpat.doc_ayuda(
    id varchar (50) NOT NULL,
    role_id integer NOT NULL DEFAULT 1,
    creado_por varchar(50) NOT NULL,
    titulo varchar(100),
    pagina varchar(12) NOT NULL,
    contenido varchar(255), --> cambiar a TEXT
    link varchar (255),     --> button_link
    boton_title varchar(55),
    ubicacion varchar(255),
    fecha_creacion timestamp without time zone,
    fecha_actualizacion timestamp without time zone,
    CONSTRAINT uk_doc_ayuda_id_pagina UNIQUE (id, pagina)
);


