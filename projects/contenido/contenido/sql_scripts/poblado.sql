-- Carga de datos
-- cpat.documentos
INSERT INTO cpat.documentos (id, contexto, role_id, nombre, descripcion, tipo_doc, ubicacion, fecha_creacion, fecha_actualizacion, modificado_por)
VALUES (1, 'contexto1', 1, 'Documento 1', 'Descripción del documento 1', 'pdf', 'ruta/al/documento1.pdf', '2023-06-19 10:00:00', '2023-06-19 10:30:00', 'usuario1');

INSERT INTO cpat.documentos (id, contexto, role_id, nombre, descripcion, tipo_doc, ubicacion, fecha_creacion, fecha_actualizacion, modificado_por)
VALUES (2, 'contexto2', 2, 'Documento 2', 'Descripción del documento 2', 'pdf', 'ruta/al/documento2.pdf', '2023-06-19 11:00:00', '2023-06-19 11:30:00', 'usuario2');

-- cpat.doc_ayuda
INSERT INTO cpat.doc_ayuda (id, contexto, role_id, creado_por, titulo, descripcion, ubicacion, fhash, fecha_creacion, fecha_actualizacion)
VALUES (1, 'public', 1, 'usuario1', 'Ayuda 1', 'Descripción de la ayuda 1', 'ruta/ayuda1.pdf', 'hash1', '2023-06-19 09:00:00', '2023-06-19 09:30:00');

INSERT INTO cpat.doc_ayuda (id, contexto, role_id, creado_por, titulo, descripcion, ubicacion, fhash, fecha_creacion, fecha_actualizacion)
VALUES (2, 'public', 2, 'usuario2', 'Ayuda 2', 'Descripción de la ayuda 2', 'ruta/ayuda2.pdf', 'hash2', '2023-06-19 08:00:00', '2023-06-19 08:30:00');


