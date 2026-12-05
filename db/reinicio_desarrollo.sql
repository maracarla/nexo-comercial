-- Resultado esperado (al ejecutar el archivo completo): TRUNCATE TABLE y COMMIT, con las 15 tablas
-- de trabajo vacías; o un error "No es la rama de desarrollo" y ningún cambio.
-- =====================================================================
-- reinicio_desarrollo.sql
-- SOLO PARA LA RAMA DESARROLLO. Vacía los datos de trabajo, para volver a aplicar
-- 005_datos_demostracion.sql y dejar la base en el punto de partida después de probar.
--
-- Cómo se usa (SQL Editor de Neon, rama desarrollo, como dueño de la base):
--   1. Ejecutar este archivo completo.
--   2. Ejecutar 005_datos_demostracion.sql completo.
--
-- Qué NO toca: la estructura (tablas, índices, permisos) ni los datos de 004 que la aplicación
-- necesita para funcionar (usuarios y sus contraseñas, roles, zonas, divisiones, actividades,
-- productos, criterio de alta, fuentes, estratos y configuración).
--
-- Protección: antes de borrar, comprueba la marca entorno = desarrollo en configuracion.
-- Esa fila existe solo en la rama desarrollo (se agregó a mano el 04/12/2026, no está en
-- ningún script). En production no existe, así que ahí el script se detiene sin cambiar nada.
-- =====================================================================

BEGIN;

-- Si no es la rama de desarrollo, se detiene acá: el error anula la transacción completa.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM configuracion WHERE clave = 'entorno' AND valor = 'desarrollo'
    ) THEN
        RAISE EXCEPTION 'No es la rama de desarrollo: no se borró nada.';
    END IF;
END
$$;

-- Las 15 tablas de trabajo, todas juntas en un solo TRUNCATE.
-- Sin CASCADE, a propósito: si alguna otra tabla tuviera filas que apunten a estas,
-- TRUNCATE da error en lugar de vaciarla también. Ante la duda, falla; nunca borra de más.
-- RESTART IDENTITY reinicia los identificadores, para que 005 vuelva a cargar los mismos números.
TRUNCATE TABLE
    auditoria,
    consulta_no_llame,
    consumo_producto,
    dato_controlado,
    direccion,
    ejecucion_proceso,
    empresa,
    empresa_actividad,
    info_producto,
    interaccion,
    interaccion_marca,
    medio_contacto,
    persona_contacto,
    registro_preliminar,
    relevamiento_comercial
RESTART IDENTITY;

COMMIT;
