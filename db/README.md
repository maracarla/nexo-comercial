# Base de datos: scripts y registro

> Actualizado: 2026-12-03 11:40

Scripts SQL de la base en Neon. Modelo de datos: `ejercicios/u4/tp/diseno/datos_y_persistencia.md`
(v3.2, en el repositorio del curso).

## Scripts

| Archivo | Qué hace | Ramas |
|---|---|---|
| `001_crear_tablas.sql` | Crea las 26 tablas del modelo, sus triggers e índices, en una transacción | desarrollo y production |
| `002_carga_inicial.sql` | Filas que el sistema necesita para funcionar (pendiente) | desarrollo y production |
| `003_datos_demostracion.sql` | Datos sintéticos para probar y mostrar el sistema (pendiente) | desarrollo y production |

**`003` en las dos ramas:** se aplica también en production porque es el entorno que ve el profesor y
las dos ramas tienen solo datos sintéticos. Si una base llega a tener datos reales, `003` no se ejecuta en ella.

## Cómo se aplica un script

1. Entrar a `console.neon.tech` **con GitHub**, proyecto `nexo-comercial`, **SQL Editor**.
2. Consulta nueva (**⊕**) y elegir la rama: primero **desarrollo**.
3. Pegar el archivo completo y **Run**. Resultado esperado: sin errores, la última instrucción es `COMMIT`.
4. Comprobar (ver la consulta de cada script) y registrar abajo.
5. Recién entonces, el **mismo archivo** en **production**, y registrar.

- **Un archivo aplicado en production no se modifica:** toda corrección va en un archivo nuevo (`004_…`).
- **Antes de production**, un error descubierto después de aplicar en desarrollo se corrige en el mismo
  archivo, borrando antes lo creado en desarrollo.
- Si falla, la transacción deshace todo: presionar **ROLLBACK** en el editor, buscar la primera pestaña
  con error, corregir y volver a ejecutar.

**⚠️ Nada de `;` dentro de los comentarios `--`:** el editor de Neon corta las instrucciones en cada `;`,
también dentro de un comentario, y la instrucción queda incompleta (`syntax error at end of input`).

## Comprobación de `001`

```sql
-- Resultado esperado: tablas = 26, triggers = 26, indices = 45
-- (26 claves primarias, 4 UNIQUE de tablas, 5 únicos parciales y 10 índices de búsqueda).
SELECT
    (SELECT count(*) FROM information_schema.tables
      WHERE table_schema = 'public' AND table_type = 'BASE TABLE') AS tablas,
    (SELECT count(*) FROM information_schema.triggers
      WHERE trigger_schema = 'public')                            AS triggers,
    (SELECT count(*) FROM pg_indexes WHERE schemaname = 'public') AS indices;
```

## Registro de aplicaciones

| Script | Rama | Fecha | Resultado |
|---|---|---|---|
| `001_crear_tablas.sql` | desarrollo | 03/12/2026 | OK (71 instrucciones; 26 tablas, 26 triggers, 45 índices). Dos intentos fallidos antes, sin efecto: `;` en comentarios y una línea de trigger faltante |