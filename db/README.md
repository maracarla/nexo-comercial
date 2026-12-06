# Base de datos: scripts y registro

> Actualizado: 2026-12-03 17:45

Scripts SQL de la base en Neon. Modelo de datos: `ejercicios/u4/tp/diseno/datos_y_persistencia.md`
(en el repositorio del curso). Explicación de ramas, usuarios y conexiones:
`aprendizajes/bases_de_datos_administradas.md` (también en el repositorio del curso).

## Scripts

| Archivo | Qué hace | Ramas |
|---|---|---|
| `001_crear_tablas.sql` | Crea las 26 tablas del modelo, sus triggers e índices, en una transacción | desarrollo y production |
| `002_credenciales_usuario.sql` | Agrega a `usuario` el usuario de acceso y el hash de la contraseña | desarrollo y production |
| `003_permisos_aplicacion.sql` | Crea el usuario de base `nexo_app` (sin contraseña) y sus permisos | desarrollo y production |
| `004_carga_inicial.sql` | Filas que el sistema necesita para funcionar: roles, usuarios (sin contraseña), zonas, divisiones, actividades, productos, criterio de alta, fuentes, estratos y configuración | desarrollo y production |
| `005_datos_demostracion.sql` | Datos sintéticos para probar y mostrar el sistema: 14 empresas con sus contactos, datos controlados, consumos e interacciones | desarrollo y production |
| `006_fuente_actividad_adicional.sql` | Agrega a `empresa_actividad` la fuente de cada actividad adicional (`fuente_id`) y la regla de que toda adicional tiene fuente | desarrollo y production |
| `reinicio_desarrollo.sql` | Vacía las 15 tablas de trabajo (sin `CASCADE`) para volver a aplicar `005`. Antes de borrar comprueba la marca `entorno = desarrollo` en `configuracion`, que existe solo en desarrollo: en production se detiene | **solo desarrollo** |
**`005` en las dos ramas:** se aplica también en production porque es el entorno que ve el profesor y
las dos ramas tienen solo datos sintéticos. Si una base llega a tener datos reales, `005` no se ejecuta en ella.

## Datos de demostración (`005`)

- **Todo es ficticio, a propósito** (este repositorio es público): nombres con "(demo)", calles y polos
  industriales ficticios, mails y webs en `example.com` (dominio reservado para ejemplos), teléfonos
  `+54 11 0000-00xx` (convención de prueba, no una numeración reservada), personas solo con cargo y
  ninguna empresa con CUIT.
- **Es la situación inicial:** no tiene auditoría ni exclusiones. Esas acciones se hacen desde la
  aplicación, que es la que registra la auditoría.
- **Las consultas al Registro "No Llame" vencen 25 días después de aplicar `005`:** se cargan con fecha de
  5 días antes del día en que se aplica, y valen 30 días. Antes de la corrección hay que renovarlas en production con un script que
  agregue una consulta nueva por teléfono, como se haría en la realidad.
- **En desarrollo, para volver al punto de partida** después de probar: ejecutar
  `reinicio_desarrollo.sql` completo y después `005` completo, los dos en la rama desarrollo.
  El reinicio vacía solo las 15 tablas de trabajo y no toca las de `004`. Antes de borrar,
  comprueba la marca `entorno = desarrollo` en `configuracion`, una fila que existe solo en
  desarrollo (agregada a mano el 04/12/2026). En production no existe, y ahí el script se
  detiene sin cambiar nada. Probado el 04/12/2026: 0 empresas después del reinicio, 14 después de `005`.
  `005` no se aplica sobre una base que ya tiene empresas.

## Usuarios de la base

| Usuario | Para qué | Dónde se usa |
|---|---|---|
| `nexo_app` | La aplicación: lee, agrega y modifica filas. No borra filas, no modifica `auditoria`, no cambia tablas | `.env` de la dell (desarrollo) y Environment de Render (production) |
| `neondb_owner` (dueño) | Aplicar los scripts de esta carpeta | Solo el SQL Editor de Neon |

## Secretos: nunca en este repositorio (es público)

- **Contraseñas de las personas:** los usuarios se crean con `hash_contrasena` vacío (no pueden iniciar
  sesión). La contraseña se carga después, en cada rama, con un `UPDATE` en el SQL Editor que no se guarda
  en ningún archivo. Tampoco el hash va al repo: con él se pueden probar contraseñas por fuerza bruta.
- **Usuario de base `nexo_app`:** se crea con SQL (`003`), sin contraseña. **No desde la consola de Neon**
  (Roles): los roles creados ahí reciben `neon_superuser` y quedan como administradores.
- **Contraseña de `nexo_app`, en cada rama:** la primera vez, una provisoria con
  `ALTER ROLE nexo_app WITH PASSWORD '…'` (la consola no restablece la contraseña de un rol que nunca
  tuvo una: "cannot update password for role without password") y enseguida **Roles → Reset password**,
  que genera la definitiva. Las veces siguientes, solo Reset password. Nunca "Download .env".
  Receta completa: `aprendizajes/bases_de_datos_administradas.md`.

## Cómo se aplica un script

1. Entrar a `console.neon.tech` **con GitHub**, proyecto `nexo-comercial`, **SQL Editor**.
2. Consulta nueva (**⊕**) y elegir la rama: primero **desarrollo**.
3. **Copiar el archivo completo desde el repo** y pegarlo. **Antes de Run**, revisar que el texto
   pegado empiece con el comentario inicial y termine en `COMMIT;`, y seleccionar todo dentro del
   editor (**Ctrl+A**). Si el editor recorta el texto, se ejecuta solo una parte, y fuera de la
   transacción (pasó con `004`). **Run**. Resultado esperado: sin errores, la última instrucción es
   `COMMIT`.
4. Comprobar (ver la consulta de cada script) y registrar abajo.
5. Recién entonces, el **mismo archivo** en **production**, y registrar.

- **Un archivo aplicado en production no se modifica:** toda corrección va en un archivo nuevo.
- **Antes de production**, un error descubierto después de aplicar en desarrollo se corrige en el mismo
  archivo, borrando antes lo creado en desarrollo.
- Si falla, la transacción deshace todo: presionar **ROLLBACK** en el editor, buscar la primera pestaña
  con error, corregir y volver a ejecutar.
- Una tabla nueva en un script futuro necesita su propio `GRANT` a `nexo_app` en ese script.

**⚠️ Nada de `;` dentro de los comentarios `--`:** el editor de Neon corta las instrucciones en cada `;`,
también dentro de un comentario, y la instrucción queda incompleta (`syntax error at end of input`).

**⚠️ Nunca ejecutar una consulta guardada en Neon:** al guardar, Neon recorta los textos largos
("the last … characters will be truncated"), y se ejecutaría un script incompleto. Siempre copiar
desde el archivo del repo.

## Comprobaciones

**`001`:**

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

**`002`:**

```sql
-- Resultado esperado: dos filas, usuario_acceso (NO, no admite nulos)
-- y hash_contrasena (YES, admite nulos).
SELECT column_name, is_nullable
FROM information_schema.columns
WHERE table_name = 'usuario' AND column_name IN ('usuario_acceso', 'hash_contrasena');
```

**`003`:**

```sql
-- Resultado esperado: dos filas, "INSERT, SELECT, UPDATE" con 25 tablas
-- e "INSERT, SELECT" con 1 tabla (auditoria).
SELECT privilegios, count(*) AS tablas
FROM (
    SELECT table_name,
           string_agg(privilege_type, ', ' ORDER BY privilege_type) AS privilegios
    FROM information_schema.role_table_grants
    WHERE grantee = 'nexo_app'
    GROUP BY table_name
) AS t
GROUP BY privilegios;
```

**`004`:**

```sql
-- Resultado esperado: roles 4, usuarios 2, sin_hash 2, usuario_rol 3, zonas 5,
-- divisiones 28, actividades 3, productos 2, criterios 1, fuentes 5, estratos 15,
-- configuracion 7.
SELECT
    (SELECT count(*) FROM rol)                  AS roles,
    (SELECT count(*) FROM usuario)              AS usuarios,
    (SELECT count(*) FROM usuario WHERE hash_contrasena IS NULL) AS sin_hash,
    (SELECT count(*) FROM usuario_rol)          AS usuario_rol,
    (SELECT count(*) FROM zona_comercial)       AS zonas,
    (SELECT count(*) FROM division_geografica)  AS divisiones,
    (SELECT count(*) FROM actividad_productiva) AS actividades,
    (SELECT count(*) FROM producto)             AS productos,
    (SELECT count(*) FROM criterio_alta)        AS criterios,
    (SELECT count(*) FROM fuente)               AS fuentes,
    (SELECT count(*) FROM estrato)              AS estratos,
    (SELECT count(*) FROM configuracion)        AS configuracion;
```

`sin_hash` baja a 0 cuando se pone la contraseña de cada usuario (por fuera del repo).

**`005`:**

```sql
-- Resultado esperado: empresas 14, direcciones 25, personas 5, medios 18, consultas 15,
-- datos_controlados 56, consumos 18, modalidades 17, interacciones 7, marcas 2, auditoria 0.
SELECT
    (SELECT count(*) FROM empresa)             AS empresas,
    (SELECT count(*) FROM direccion)           AS direcciones,
    (SELECT count(*) FROM persona_contacto)    AS personas,
    (SELECT count(*) FROM medio_contacto)      AS medios,
    (SELECT count(*) FROM consulta_no_llame)   AS consultas,
    (SELECT count(*) FROM dato_controlado)     AS datos_controlados,
    (SELECT count(*) FROM consumo_producto)    AS consumos,
    (SELECT count(*) FROM info_producto)       AS modalidades,
    (SELECT count(*) FROM interaccion)         AS interacciones,
    (SELECT count(*) FROM interaccion_marca)   AS marcas,
    (SELECT count(*) FROM auditoria)           AS auditoria;
```

Y la conexión: en la dell, `pytest -v -m integration` (`1 passed`); en Render,
`/salud/db` (`{"base":"ok"}`).


**`006`:**

```sql
-- Resultado esperado: fuente_id_admite_vacio YES, regla 1, nexo_app_puede_cargarla t.
SELECT
    (SELECT is_nullable
     FROM information_schema.columns
     WHERE table_name = 'empresa_actividad' AND column_name = 'fuente_id') AS fuente_id_admite_vacio,
    (SELECT count(*)
     FROM pg_constraint
     WHERE conname = 'ck_empresa_actividad_adicional_con_fuente')       AS regla,
    has_column_privilege('nexo_app', 'empresa_actividad', 'fuente_id', 'INSERT') AS nexo_app_puede_cargarla;
```

## Registro de aplicaciones

| Script | Rama | Fecha | Resultado |
|---|---|---|---|
| `001_crear_tablas.sql` | desarrollo | 03/12/2026 | OK (71 instrucciones; 26 tablas, 26 triggers, 45 índices). Dos intentos fallidos antes, sin efecto: `;` en comentarios y una línea de trigger faltante |
| `001_crear_tablas.sql` | production | 03/12/2026 | OK (71 instrucciones; 26 tablas, 26 triggers, 45 índices). Un intento fallido antes, sin efecto: se ejecutó la consulta guardada en Neon, recortada |
| `002_credenciales_usuario.sql` | desarrollo | 03/12/2026 | OK (dos columnas nuevas en `usuario`) |
| `002_credenciales_usuario.sql` | production | 03/12/2026 | OK (dos columnas nuevas en `usuario`) |
| `003_permisos_aplicacion.sql` | desarrollo | 03/12/2026 | OK (25 tablas con leer, agregar y modificar; `auditoria` con leer y agregar). Contraseña puesta y `.env` de la dell con `nexo_app` (prueba de integración OK) |
| `003_permisos_aplicacion.sql` | production | 03/12/2026 | OK (igual que en desarrollo). Contraseña puesta y Render con `nexo_app` (`/salud/db` OK) |
| `004_carga_inicial.sql` | desarrollo | 03/12/2026 | OK (4 roles, 2 usuarios sin contraseña, 5 zonas, 28 divisiones, 3 actividades, 2 productos, 1 criterio, 5 fuentes, 15 estratos, 7 parámetros). Un intento fallido antes: el texto pegado quedó recortado y se ejecutaron solo el último `INSERT` y el `COMMIT`, fuera de la transacción. Quedaron 7 filas en `configuracion`: se borraron y se ejecutó el archivo completo |
| `004_carga_inicial.sql` | production | 03/12/2026 | OK (los mismos conteos que en desarrollo) |
| `005_datos_demostracion.sql` | desarrollo | 03/12/2026 | OK (14 empresas, 25 direcciones, 5 personas, 18 medios, 15 consultas, 56 datos controlados, 18 consumos, 17 modalidades, 7 interacciones, 2 marcas, sin auditoría) |
| `005_datos_demostracion.sql` | production | 03/12/2026 | OK (13 instrucciones, los mismos conteos que en desarrollo). Las consultas al Registro "No Llame" tienen fecha 28/11/2026 y vencen el 28/12/2026 |
| `006_fuente_actividad_adicional.sql` | desarrollo | 05/12/2026 | OK (4 instrucciones; columna `fuente_id` en `empresa_actividad` y la regla `ck_empresa_actividad_adicional_con_fuente`; `nexo_app` puede cargarla). Antes se comprobó que no había actividades adicionales (14 principales) |
| `006_fuente_actividad_adicional.sql` | production | 05/12/2026 | OK (igual que en desarrollo). Antes se comprobó que no había actividades adicionales (14 principales) |