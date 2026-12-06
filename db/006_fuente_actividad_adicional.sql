-- Resultado esperado (al ejecutar el archivo completo): empresa_actividad con la columna
-- fuente_id y la regla de que toda actividad adicional tiene fuente, o ningún cambio si falla.
-- =====================================================================
-- 006_fuente_actividad_adicional.sql
-- Registra de qué fuente vino cada actividad adicional de una empresa
-- (maestro, sección 11.1, pantalla 1 parte 2, decisión del 05/12/2026).
--
-- La actividad principal no la usa: su procedencia está en dato_controlado.
-- Las adicionales no se verifican en esta etapa: la columna registra procedencia, no calidad.
--
-- Cómo se aplica: igual que los anteriores (db/README.md), primero en desarrollo.
-- Antes de aplicarlo en production, comprobar que no haya actividades adicionales
-- sin fuente: si las hay, la regla falla y la transacción deshace todo.
-- =====================================================================


BEGIN;

-- Resultado esperado: la columna nueva, vacía en las filas existentes (todas principales).
-- Fuente de la actividad, solo para las adicionales.
-- La principal registra su procedencia en dato_controlado.
ALTER TABLE empresa_actividad
    ADD COLUMN fuente_id integer REFERENCES fuente (id);

-- Resultado esperado: la regla creada. Si ya hubiera una adicional sin fuente, falla.
-- Toda actividad adicional tiene fuente.
ALTER TABLE empresa_actividad
    ADD CONSTRAINT ck_empresa_actividad_adicional_con_fuente
    CHECK (principal OR fuente_id IS NOT NULL);

COMMIT;