# Base de datos: scripts y registro

> Actualizado: 2026-12-03 14:20

Scripts SQL de la base en Neon. Modelo de datos: `ejercicios/u4/tp/diseno/datos_y_persistencia.md`
(en el repositorio del curso).

## Scripts

| Archivo | Qué hace | Ramas |
|---|---|---|
| `001_crear_tablas.sql` | Crea las 26 tablas del modelo, sus triggers e índices, en una transacción | desarrollo y production |
| `002_credenciales_usuario.sql` | Agrega a `usuario` el usuario de acceso y el hash de la contraseña | desarrollo y production |
| `003_permisos_aplicacion.sql` | Permisos del usuario de base limitado con el que se conecta la aplicación (pendiente) | desarrollo y production |
| `004_carga_inicial.sql` | Filas que el sistema necesita para funcionar (pendiente) | desarrollo y production |
| `005_datos_demostracion.sql` | Datos sintéticos para probar y mostrar el sistema (pendiente) | desarrollo y production |

**`005` en las dos ramas:** se aplica también en production porque es el entorno que ve el profesor y
las dos ramas tienen solo datos sintéticos. Si una base llega a tener datos reales, `005` no se ejecuta en ella.

## Secretos: nunca en este repositorio (es público)

- **Contraseñas de las personas:** los usuarios se crean con `hash_contrasena` vacío (no pueden iniciar
  sesión). La contraseña se carga después, en cada rama, con un `UPDATE` en el SQL Editor que no se guarda
  en ningún archivo. Tampoco el hash va al repo: con él se pueden probar contraseñas por fuerza bruta.
- **Usuario de base de la aplicación:** se crea desde la consola de Neon (**Roles**), que genera su
  contraseña. Al repo va solo el script de permisos (`003`). Su cadena de conexión va al `.env` de la dell
  (desarrollo) y a la configuración de Render (production).

## Cómo se aplica un script

1. Entrar a `console.neon.tech` **con GitHub**, proyecto `nexo-comercial`, **SQL Editor**.
2. Consulta nueva (**⊕**) y elegir la rama: primero **desarrollo**.
3. **Copiar el archivo completo desde el repo** y pegarlo; **Run**. Resultado esperado: sin errores,
   la última instrucción es `COMMIT`.
4. Comprobar (ver la consulta de cada script) y registrar abajo.
5. Recién entonces, el **mismo archivo** en **production**, y registrar.

- **Un archivo aplicado en production no se modifica:** toda corrección va en un archivo nuevo.
- **Antes de production**, un error descubierto después de aplicar en desarrollo se corrige en el mismo
  archivo, borrando antes lo creado en desarrollo.
- Si falla, la transacción deshace todo: presionar **ROLLBACK** en el editor, buscar la primera pestaña
  con error, corregir y volver a ejecutar.
- Los scripts se aplican con el usuario dueño de la base (el del SQL Editor), no con el de la aplicación.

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

## Registro de aplicaciones

| Script | Rama | Fecha | Resultado |
|---|---|---|---|
| `001_crear_tablas.sql` | desarrollo | 03/12/2026 | OK (71 instrucciones; 26 tablas, 26 triggers, 45 índices). Dos intentos fallidos antes, sin efecto: `;` en comentarios y una línea de trigger faltante |
| `001_crear_tablas.sql` | production | 03/12/2026 | OK (71 instrucciones; 26 tablas, 26 triggers, 45 índices). Un intento fallido antes, sin efecto: se ejecutó la consulta guardada en Neon, recortada |
| `002_credenciales_usuario.sql` | desarrollo | 03/12/2026 | OK (dos columnas nuevas en `usuario`) |
| `002_credenciales_usuario.sql` | production | 03/12/2026 | OK (dos columnas nuevas en `usuario`) |