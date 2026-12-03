-- Resultado esperado (al ejecutar el archivo completo): el usuario de base nexo_app
-- creado, sin contraseña, con permiso para leer, agregar y modificar filas en todas
-- las tablas menos auditoria (solo leer y agregar), o ningún cambio si algo falla.
-- =====================================================================
-- 003_permisos_aplicacion.sql
-- Usuario de base limitado con el que se conecta la aplicación (uno solo para todas
-- las personas: quién es cada una lo resuelve la aplicación con la tabla usuario).
--
-- Se crea con SQL y no desde la consola de Neon: los roles creados en la consola
-- reciben neon_superuser y quedarían como administradores.
-- Se crea sin contraseña: este repositorio es público. La contraseña se pone
-- después, en cada rama, por fuera del repo.
-- Los roles de Neon son por rama: este script se aplica en cada una.
-- Una tabla nueva en un script futuro necesita su propio GRANT en ese script.
-- =====================================================================

BEGIN;

-- El usuario, con permiso para conectarse y sin ningún otro atributo.
CREATE ROLE nexo_app LOGIN;

-- Puede usar el esquema donde están las tablas (no crear objetos en él).
GRANT USAGE ON SCHEMA public TO nexo_app;

-- Leer, agregar y modificar filas. Sin DELETE: el modelo no borra, da de baja.
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO nexo_app;

-- La auditoría solo crece: puede leerla y agregar filas, nunca modificarlas.
REVOKE UPDATE ON auditoria FROM nexo_app;

-- Usar las secuencias que generan los identificadores al agregar filas.
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO nexo_app;

COMMIT;