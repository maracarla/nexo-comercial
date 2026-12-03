-- Resultado esperado (al ejecutar el archivo completo): la tabla usuario con dos
-- columnas nuevas, usuario_acceso y hash_contrasena, o ningún cambio si algo falla.
-- =====================================================================
-- 002_credenciales_usuario.sql
-- Agrega a usuario lo necesario para iniciar sesión en la aplicación.
-- Decisión del 03/12/2026: usuario de acceso y hash de la contraseña en la base.
--
-- Nunca va en este repositorio (es público) ni la contraseña ni su hash.
-- Los usuarios se crean con el hash vacío y la contraseña se carga después,
-- por fuera del repo, directo en cada rama.
-- =====================================================================

BEGIN;

ALTER TABLE usuario
    -- Nombre con el que la persona inicia sesión. Único: identifica a una sola persona.
    ADD COLUMN usuario_acceso   text NOT NULL UNIQUE,
    -- Hash de la contraseña (nunca la contraseña). Vacío: el usuario no puede iniciar sesión.
    ADD COLUMN hash_contrasena  text;

COMMIT;