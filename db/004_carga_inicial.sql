-- Resultado esperado (al ejecutar el archivo completo): los datos que el sistema necesita
-- para funcionar (4 roles, 2 usuarios sin contraseña, 5 zonas, 28 divisiones, 3 actividades,
-- 2 productos, el criterio de alta 1, 5 fuentes, 15 estratos y 7 parámetros de configuración),
-- o ningún cambio si algo falla.
-- =====================================================================
-- 004_carga_inicial.sql
-- Datos iniciales de la Entrega 2. Decisiones del 03/12/2026 (maestro, sección 11.1).
--
-- Las filas se buscan por su nombre, nunca por un id escrito a mano: los id los genera
-- la base y no tienen por qué coincidir entre desarrollo y production.
-- Los usuarios se crean sin hash: no pueden iniciar sesión hasta que se les pone la
-- contraseña, por fuera de este repositorio (es público), en cada rama.
-- Los datos de demostración (empresas, contactos, interacciones) van en 005.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- 1. Roles, usuarios y roles de cada usuario
-- ---------------------------------------------------------------------

-- Los cuatro roles del modelo. El MVP controla solo el rol Gerente.
INSERT INTO rol (nombre) VALUES
    ('Administrador'),
    ('Gerente'),
    ('Asistente'),
    ('Consulta');

-- Las dos personas que usan el sistema, sin nombres reales (el repositorio es público).
-- hash_contrasena queda vacío: sin hash no se inicia sesión.
INSERT INTO usuario (nombre, usuario_acceso) VALUES
    ('Gerente 1', 'gerente1'),
    ('Gerente 2', 'gerente2');

-- gerente1 es Gerente y Administrador, gerente2 es solo Gerente.
INSERT INTO usuario_rol (usuario_id, rol_id)
SELECT u.id, r.id
FROM (VALUES
        ('gerente1', 'Gerente'),
        ('gerente1', 'Administrador'),
        ('gerente2', 'Gerente')
     ) AS a (usuario_acceso, rol)
JOIN usuario u ON u.usuario_acceso = a.usuario_acceso
JOIN rol     r ON r.nombre         = a.rol;

-- ---------------------------------------------------------------------
-- 2. Zonas comerciales y divisiones geográficas
-- ---------------------------------------------------------------------

-- Las cinco zonas. Las define el Gerente y se pueden cambiar.
INSERT INTO zona_comercial (nombre) VALUES
    ('CABA'),
    ('Zona Norte'),
    ('Zona Oeste'),
    ('Zona Sur'),
    ('Gran La Plata');

-- CABA como una sola división (sin comunas), los 24 partidos y La Plata, Berisso y Ensenada.
INSERT INTO division_geografica (pais, nombre, zona_id)
SELECT 'Argentina', d.nombre, z.id
FROM (VALUES
        ('Ciudad Autónoma de Buenos Aires', 'CABA'),
        ('Vicente López',                   'Zona Norte'),
        ('San Isidro',                      'Zona Norte'),
        ('San Fernando',                    'Zona Norte'),
        ('Tigre',                           'Zona Norte'),
        ('San Miguel',                      'Zona Norte'),
        ('Malvinas Argentinas',             'Zona Norte'),
        ('José C. Paz',                     'Zona Norte'),
        ('General San Martín',              'Zona Oeste'),
        ('Tres de Febrero',                 'Zona Oeste'),
        ('Hurlingham',                      'Zona Oeste'),
        ('Ituzaingó',                       'Zona Oeste'),
        ('Morón',                           'Zona Oeste'),
        ('Merlo',                           'Zona Oeste'),
        ('Moreno',                          'Zona Oeste'),
        ('La Matanza',                      'Zona Oeste'),
        ('Avellaneda',                      'Zona Sur'),
        ('Lanús',                           'Zona Sur'),
        ('Lomas de Zamora',                 'Zona Sur'),
        ('Almirante Brown',                 'Zona Sur'),
        ('Esteban Echeverría',              'Zona Sur'),
        ('Ezeiza',                          'Zona Sur'),
        ('Quilmes',                         'Zona Sur'),
        ('Berazategui',                     'Zona Sur'),
        ('Florencio Varela',                'Zona Sur'),
        ('La Plata',                        'Gran La Plata'),
        ('Berisso',                         'Gran La Plata'),
        ('Ensenada',                        'Gran La Plata')
     ) AS d (nombre, zona)
JOIN zona_comercial z ON z.nombre = d.zona;

-- ---------------------------------------------------------------------
-- 3. Actividades productivas y productos
-- ---------------------------------------------------------------------

-- Actividades productivas (lo que produce la empresa), no rubros económicos formales.
INSERT INTO actividad_productiva (nombre) VALUES
    ('Panadería'),
    ('Confitería'),
    ('Chocolatería');

-- La oferta inicial. La demanda se calcula en toneladas por mes.
INSERT INTO producto (nombre, unidad_base) VALUES
    ('Azúcar', 't/mes'),
    ('Harina', 't/mes');

-- ---------------------------------------------------------------------
-- 4. Criterio de alta, fuentes y estratos
-- ---------------------------------------------------------------------

-- Versión 1 del criterio de alta: Argentina, las tres actividades y las cinco zonas.
-- Guarda los id (no los nombres) para que siga valiendo si se cambia un nombre.
INSERT INTO criterio_alta (version, vigente_desde, definicion)
SELECT 1, DATE '2026-12-03',
       jsonb_build_object(
           'pais',          'Argentina',
           'actividad_ids', (SELECT jsonb_agg(id ORDER BY id) FROM actividad_productiva),
           'zona_ids',      (SELECT jsonb_agg(id ORDER BY id) FROM zona_comercial)
       );

-- Fuentes de consulta manual, aprobadas por gerente1.
-- tiene_datos_personales dice si la fuente PUEDE traer datos de personas, no que se recopilen.
-- La cartera previa del ingenio no se carga: falta confirmar que exista y que se pueda usar.
INSERT INTO fuente (nombre, tipo, forma_acceso, condiciones_uso, costo,
                    tiene_datos_personales, aprobada_por, aprobada_en, activa)
SELECT f.nombre, 'externa', 'manual', f.condiciones_uso, 'Sin costo',
       f.tiene_datos_personales, u.id, DATE '2026-12-03', true
FROM (VALUES
        ('Google Maps',
         'Consulta manual de la ficha pública del comercio. Puede incluir nombres de propietarios u otras personas.',
         true),
        ('Sitio oficial de la empresa',
         'Consulta manual de la información que publica la propia empresa.',
         false),
        ('LinkedIn',
         'Solo consulta manual. Sin extracción automática: sus condiciones la prohíben.',
         true),
        ('Directorios comerciales',
         'Consulta manual de guías y directorios públicos. Pueden incluir nombres de personas de contacto o titulares.',
         true),
        ('Recomendación de un tercero',
         'No se registra quién hizo la recomendación.',
         false)
     ) AS f (nombre, condiciones_uso, tiene_datos_personales)
CROSS JOIN usuario u
WHERE u.usuario_acceso = 'gerente1';

-- Un estrato por cada actividad y zona (3 x 5 = 15), sin meta de cobertura.
INSERT INTO estrato (actividad_id, zona_id)
SELECT a.id, z.id
FROM actividad_productiva a
CROSS JOIN zona_comercial z;

-- ---------------------------------------------------------------------
-- 5. Configuración
-- ---------------------------------------------------------------------

-- Listas configurables: cada valor con su código (fijo, es lo que se guarda) y su etiqueta
-- (lo que se ve, la puede cambiar el Gerente). Cortes de la priorización y referencia de volumen.
INSERT INTO configuracion (clave, valor) VALUES
    ('lista_motivo', '[
        {"codigo": "verificar", "etiqueta": "Verificar datos"},
        {"codigo": "relevar",   "etiqueta": "Relevar información comercial"},
        {"codigo": "otro",      "etiqueta": "Otro"}
    ]'),
    ('lista_resultado', '[
        {"codigo": "sin_respuesta",      "etiqueta": "Sin respuesta",                             "comunicacion_lograda": false},
        {"codigo": "mensaje_dejado",     "etiqueta": "Se dejó un mensaje",                        "comunicacion_lograda": false},
        {"codigo": "no_es_la_empresa",   "etiqueta": "Respondió alguien que no es de la empresa", "comunicacion_lograda": false},
        {"codigo": "hablo_con_empresa",  "etiqueta": "Se habló con alguien de la empresa",        "comunicacion_lograda": true},
        {"codigo": "pidio_no_contactar", "etiqueta": "Pidió no ser contactado",                   "comunicacion_lograda": true}
    ]'),
    ('lista_disposicion', '[
        {"codigo": "dispuesta",    "etiqueta": "Dispuesta a evaluar otro proveedor"},
        {"codigo": "no_dispuesta", "etiqueta": "No le interesa cambiar de proveedor"}
    ]'),
    ('lista_solicitud', '[
        {"codigo": "propuesta",      "etiqueta": "Pidió una propuesta"},
        {"codigo": "muestra",        "etiqueta": "Pidió una muestra"},
        {"codigo": "especificacion", "etiqueta": "Pidió la especificación técnica"},
        {"codigo": "otra",           "etiqueta": "Otra (detallar en la observación)"}
    ]'),
    ('lista_accion', '[
        {"codigo": "oferta", "etiqueta": "Se hizo una oferta en esta interacción"}
    ]'),
    ('priorizacion_franjas', '{"franja_alta_desde": 10, "franja_media_desde": 3}'),
    ('referencia_volumen', '300');

COMMIT;
