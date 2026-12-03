-- Resultado esperado (al ejecutar el archivo completo): 14 empresas de demostración con sus
-- actividades, direcciones, personas, medios, consultas al Registro No Llame, datos controlados,
-- consumos estimados, modalidades de abastecimiento e interacciones, o ningún cambio si algo falla.
-- =====================================================================
-- 005_datos_demostracion.sql
-- Datos SINTÉTICOS para probar y mostrar el MVP. Decisiones del 03/12/2026.
-- Requiere 004 (usuarios, zonas, divisiones, actividades, productos, criterio y fuentes).
--
-- Todo es inventado a propósito (el repositorio es público):
--   nombres con "(demo)", calles ficticias, polos industriales ficticios,
--   mails y webs en example.com (dominio reservado para ejemplos),
--   teléfonos +54 11 0000-00xx (convención de prueba, no una numeración reservada),
--   personas solo con cargo, sin nombre, y ninguna empresa con CUIT.
-- Es la situación inicial: no hay auditoría ni exclusiones precargadas. Las acciones
-- (excluir, marcar No contactable, descartar) se muestran en vivo desde la aplicación.
-- Las fechas son relativas al día en que se aplica: las consultas al Registro No Llame
-- vencen a los 30 días y hay que renovarlas antes de la corrección (script aparte).
--
-- Casos (lista priorizada del estrato Panadería, Zona Norte, en orden):
--   B alta y en polo, A alta, C media y en polo (más azúcar sin determinar),
--   H media, F media, G media (teléfono inscripto, sigue por el mail),
--   D baja (cero conocido: compra todo directo), E al final (sin determinar).
--   I No contactable (no aparece). J y K en Confitería, CABA (J con la consulta vencida).
--   L y M Identificadas (M parecida a A, en la misma división). N Descartada.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- 1. Empresas
-- ---------------------------------------------------------------------

-- Alta manual con Google Maps como fuente del alta, criterio de alta 1.
-- Las empresas se identifican en este script por su nombre (comercial o, si no hay, razón social).
INSERT INTO empresa (nombre_comercial, razon_social, avance, motivo_descarte,
                     no_contactable, origen_alta, fuente_alta_id, criterio_alta_id)
SELECT e.nombre_comercial, e.razon_social, e.avance, e.motivo_descarte,
       e.no_contactable, 'manual', f.id, c.id
FROM (VALUES
        ('Panadería Alfa (demo)',    NULL::text,                    'verificado',   NULL::text, false),
        ('Panadería Beta (demo)',    NULL,                          'verificado',   NULL,       false),
        ('Panadería Gamma (demo)',   NULL,                          'verificado',   NULL,       false),
        ('Panadería Delta (demo)',   NULL,                          'verificado',   NULL,       false),
        ('Panadería Épsilon (demo)', NULL,                          'verificado',   NULL,       false),
        ('Panadería Zeta (demo)',    NULL,                          'verificado',   NULL,       false),
        ('Panadería Eta (demo)',     NULL,                          'verificado',   NULL,       false),
        ('Panadería Theta (demo)',   NULL,                          'verificado',   NULL,       false),
        ('Panadería Iota (demo)',    NULL,                          'verificado',   NULL,       true),
        ('Confitería Kappa (demo)',  NULL,                          'verificado',   NULL,       false),
        ('Confitería Lambda (demo)', NULL,                          'verificado',   NULL,       false),
        ('Chocolatería Mu (demo)',   NULL,                          'identificado', NULL,       false),
        (NULL,                       'Alfa Panificados SRL (demo)', 'identificado', NULL,       false),
        ('Confitería Ny (demo)',     NULL,                          'descartado',   'no_existe', false)
     ) AS e (nombre_comercial, razon_social, avance, motivo_descarte, no_contactable)
CROSS JOIN fuente f
CROSS JOIN criterio_alta c
WHERE f.nombre = 'Google Maps'
  AND c.version = 1;

-- Una actividad principal por empresa.
INSERT INTO empresa_actividad (empresa_id, actividad_id, principal)
SELECT em.id, a.id, true
FROM (VALUES
        ('Panadería Alfa (demo)',       'Panadería'),
        ('Panadería Beta (demo)',       'Panadería'),
        ('Panadería Gamma (demo)',      'Panadería'),
        ('Panadería Delta (demo)',      'Panadería'),
        ('Panadería Épsilon (demo)',    'Panadería'),
        ('Panadería Zeta (demo)',       'Panadería'),
        ('Panadería Eta (demo)',        'Panadería'),
        ('Panadería Theta (demo)',      'Panadería'),
        ('Panadería Iota (demo)',       'Panadería'),
        ('Confitería Kappa (demo)',     'Confitería'),
        ('Confitería Lambda (demo)',    'Confitería'),
        ('Chocolatería Mu (demo)',      'Chocolatería'),
        ('Alfa Panificados SRL (demo)', 'Panadería'),
        ('Confitería Ny (demo)',        'Confitería')
     ) AS v (empresa, actividad)
JOIN empresa em             ON coalesce(em.nombre_comercial, em.razon_social) = v.empresa
JOIN actividad_productiva a ON a.nombre = v.actividad;

-- ---------------------------------------------------------------------
-- 2. Direcciones
-- ---------------------------------------------------------------------

-- Todas tienen dirección propia. Las verificadas, además, una dirección de entrega principal.
-- B y C reciben en un polo industrial (ficticio): eso las adelanta dentro de su franja.
-- M está en la misma división que A, para el caso de posible duplicado.
INSERT INTO direccion (empresa_id, tipo, principal, calle, numero, division_id, polo_industrial)
SELECT em.id, v.tipo, v.principal, v.calle, v.numero, d.id, v.polo
FROM (VALUES
        ('Panadería Alfa (demo)',       'propia',  false, 'Calle Ejemplo',            '101', 'San Isidro',          NULL::text),
        ('Panadería Alfa (demo)',       'entrega', true,  'Calle Ejemplo',            '101', 'San Isidro',          NULL),
        ('Panadería Beta (demo)',       'propia',  false, 'Calle Ejemplo',            '202', 'Tigre',               NULL),
        ('Panadería Beta (demo)',       'entrega', true,  'Calle Ejemplo Industrial', '10',  'Tigre',               'Polo Industrial Norte (demo)'),
        ('Panadería Gamma (demo)',      'propia',  false, 'Calle Ejemplo',            '303', 'San Fernando',        NULL),
        ('Panadería Gamma (demo)',      'entrega', true,  'Calle Ejemplo Industrial', '20',  'San Fernando',        'Polo Industrial Norte (demo)'),
        ('Panadería Delta (demo)',      'propia',  false, 'Calle Ejemplo',            '404', 'Vicente López',       NULL),
        ('Panadería Delta (demo)',      'entrega', true,  'Calle Ejemplo',            '404', 'Vicente López',       NULL),
        ('Panadería Épsilon (demo)',    'propia',  false, 'Calle Ejemplo',            '505', 'San Miguel',          NULL),
        ('Panadería Épsilon (demo)',    'entrega', true,  'Calle Ejemplo',            '505', 'San Miguel',          NULL),
        ('Panadería Zeta (demo)',       'propia',  false, 'Calle Ejemplo',            '606', 'Malvinas Argentinas', NULL),
        ('Panadería Zeta (demo)',       'entrega', true,  'Calle Ejemplo',            '606', 'Malvinas Argentinas', NULL),
        ('Panadería Eta (demo)',        'propia',  false, 'Calle Ejemplo',            '707', 'José C. Paz',         NULL),
        ('Panadería Eta (demo)',        'entrega', true,  'Calle Ejemplo',            '707', 'José C. Paz',         NULL),
        ('Panadería Theta (demo)',      'propia',  false, 'Calle Ejemplo',            '808', 'Vicente López',       NULL),
        ('Panadería Theta (demo)',      'entrega', true,  'Calle Ejemplo',            '808', 'Vicente López',       NULL),
        ('Panadería Iota (demo)',       'propia',  false, 'Calle Ejemplo',            '909', 'San Isidro',          NULL),
        ('Panadería Iota (demo)',       'entrega', true,  'Calle Ejemplo',            '909', 'San Isidro',          NULL),
        ('Confitería Kappa (demo)',     'propia',  false, 'Calle Ejemplo',            '110', 'Ciudad Autónoma de Buenos Aires', NULL),
        ('Confitería Kappa (demo)',     'entrega', true,  'Calle Ejemplo',            '110', 'Ciudad Autónoma de Buenos Aires', NULL),
        ('Confitería Lambda (demo)',    'propia',  false, 'Calle Ejemplo',            '120', 'Ciudad Autónoma de Buenos Aires', NULL),
        ('Confitería Lambda (demo)',    'entrega', true,  'Calle Ejemplo',            '120', 'Ciudad Autónoma de Buenos Aires', NULL),
        ('Chocolatería Mu (demo)',      'propia',  false, 'Calle Ejemplo',            '130', 'Morón',               NULL),
        ('Alfa Panificados SRL (demo)', 'propia',  false, 'Calle Ejemplo',            '140', 'San Isidro',          NULL),
        ('Confitería Ny (demo)',        'propia',  false, 'Calle Ejemplo',            '150', 'Quilmes',             NULL)
     ) AS v (empresa, tipo, principal, calle, numero, division, polo)
JOIN empresa em             ON coalesce(em.nombre_comercial, em.razon_social) = v.empresa
JOIN division_geografica d  ON d.nombre = v.division;

-- ---------------------------------------------------------------------
-- 3. Personas y medios de contacto
-- ---------------------------------------------------------------------

-- Personas solo con cargo, sin nombre. Zeta tiene dos, para excluir en vivo a una sola.
INSERT INTO persona_contacto (empresa_id, cargo)
SELECT em.id, v.cargo
FROM (VALUES
        ('Panadería Alfa (demo)',   'Encargado de compras'),
        ('Panadería Beta (demo)',   'Dueño'),
        ('Panadería Zeta (demo)',   'Dueño'),
        ('Panadería Zeta (demo)',   'Encargado de compras'),
        ('Confitería Kappa (demo)', 'Encargada de compras')
     ) AS v (empresa, cargo)
JOIN empresa em ON coalesce(em.nombre_comercial, em.razon_social) = v.empresa;

-- Un teléfono general por empresa. Alfa, Eta y Kappa tienen además un mail. El dueño de Zeta,
-- un WhatsApp personal (sacado de un directorio, sin confirmar).
-- Válidos: los de las verificadas, confirmados con el sitio oficial, salvo el teléfono de Alfa,
-- que se confirmó porque respondieron en la llamada de hace 2 días (ver interacciones).
INSERT INTO medio_contacto (empresa_id, persona_id, tipo, valor, valido, tipo_evidencia)
SELECT em.id, p.id, v.tipo, v.valor, v.valido, v.evidencia
FROM (VALUES
        ('Panadería Alfa (demo)',       NULL::text, 'telefono', '+54 11 0000-0001',        true,  'respondio'),
        ('Panadería Alfa (demo)',       NULL,       'mail',     'compras@alfa.example.com', true,  'sitio_oficial'),
        ('Panadería Beta (demo)',       NULL,       'telefono', '+54 11 0000-0002',        true,  'sitio_oficial'),
        ('Panadería Gamma (demo)',      NULL,       'telefono', '+54 11 0000-0003',        true,  'sitio_oficial'),
        ('Panadería Delta (demo)',      NULL,       'telefono', '+54 11 0000-0004',        true,  'sitio_oficial'),
        ('Panadería Épsilon (demo)',    NULL,       'telefono', '+54 11 0000-0005',        true,  'sitio_oficial'),
        ('Panadería Zeta (demo)',       NULL,       'telefono', '+54 11 0000-0006',        true,  'sitio_oficial'),
        ('Panadería Zeta (demo)',       'Dueño',    'whatsapp', '+54 11 0000-0016',        false, NULL::text),
        ('Panadería Eta (demo)',        NULL,       'telefono', '+54 11 0000-0007',        true,  'sitio_oficial'),
        ('Panadería Eta (demo)',        NULL,       'mail',     'ventas@eta.example.com',   true,  'sitio_oficial'),
        ('Panadería Theta (demo)',      NULL,       'telefono', '+54 11 0000-0008',        true,  'sitio_oficial'),
        ('Panadería Iota (demo)',       NULL,       'telefono', '+54 11 0000-0009',        true,  'sitio_oficial'),
        ('Confitería Kappa (demo)',     NULL,       'telefono', '+54 11 0000-0010',        true,  'sitio_oficial'),
        ('Confitería Kappa (demo)',     NULL,       'mail',     'compras@kappa.example.com', true, 'sitio_oficial'),
        ('Confitería Lambda (demo)',    NULL,       'telefono', '+54 11 0000-0011',        true,  'sitio_oficial'),
        ('Chocolatería Mu (demo)',      NULL,       'telefono', '+54 11 0000-0012',        false, NULL),
        ('Alfa Panificados SRL (demo)', NULL,       'telefono', '+54 11 0000-0013',        false, NULL),
        ('Confitería Ny (demo)',        NULL,       'telefono', '+54 11 0000-0014',        false, NULL)
     ) AS v (empresa, cargo, tipo, valor, valido, evidencia)
JOIN empresa em ON coalesce(em.nombre_comercial, em.razon_social) = v.empresa
LEFT JOIN persona_contacto p ON p.empresa_id = em.id AND p.cargo = v.cargo;

-- Una consulta al Registro No Llame por cada teléfono y WhatsApp, de hace 5 días.
-- Excepciones: el teléfono de Eta figura inscripto, y el de Kappa tiene la consulta vencida
-- (40 días). Los mails no se consultan.
INSERT INTO consulta_no_llame (medio_id, fecha, inscripto)
SELECT m.id,
       CASE WHEN m.valor = '+54 11 0000-0010' THEN current_date - 40
            ELSE current_date - 5 END,
       (m.valor = '+54 11 0000-0007')
FROM medio_contacto m
WHERE m.tipo IN ('telefono', 'whatsapp');

-- ---------------------------------------------------------------------
-- 4. Datos controlados de la verificación
-- ---------------------------------------------------------------------

-- Un dato controlado por condición: existencia, actividad productiva, dirección propia y
-- cada medio de contacto (todos, también los que no son válidos). Cada fila con su fuente.
-- Verificadas: existencia, actividad y dirección confirmadas por gerente1 con el sitio oficial
-- (en la demostración, el sitio oficial de cada empresa publica esos datos).
-- La actividad es solo la principal: es lo que se verifica en el MVP (limitación declarada).
-- Medios: confirmados los válidos, con su propia evidencia (el teléfono de Alfa, porque
-- respondieron en la llamada). El WhatsApp del dueño de Zeta, pendiente, de un directorio.
-- Identificadas (Mu y Alfa Panificados): todo de Google Maps y pendiente.
-- La Descartada no lleva datos controlados.
INSERT INTO dato_controlado (entidad, entidad_id, campo, valor, origen, estado,
                             fecha_verificacion, verificado_por, registrado_por,
                             tipo_evidencia, fuente_id)
SELECT x.entidad, x.entidad_id, x.campo, x.valor, 'fuente',
       CASE WHEN x.confirmado THEN 'confirmado' ELSE 'pendiente' END,
       CASE WHEN x.confirmado THEN current_date - x.dias END,
       CASE WHEN x.confirmado THEN u.id END,
       u.id,
       CASE WHEN x.confirmado THEN x.evidencia END,
       f.id
FROM (
        -- Existencia de la empresa
        SELECT 'empresa' AS entidad, em.id AS entidad_id, 'existencia' AS campo,
               'existe' AS valor,
               (em.avance = 'verificado') AS confirmado,
               CASE WHEN em.avance = 'verificado' THEN 'Sitio oficial de la empresa'
                    ELSE 'Google Maps' END AS fuente,
               'sitio_oficial' AS evidencia, 7 AS dias
        FROM empresa em
        WHERE em.avance IN ('verificado', 'identificado')
        UNION ALL
        -- Actividad productiva principal (el valor es el id de la actividad)
        SELECT 'empresa', em.id, 'actividad_productiva', ea.actividad_id::text,
               (em.avance = 'verificado'),
               CASE WHEN em.avance = 'verificado' THEN 'Sitio oficial de la empresa'
                    ELSE 'Google Maps' END,
               'sitio_oficial', 7
        FROM empresa em
        JOIN empresa_actividad ea ON ea.empresa_id = em.id AND ea.principal
        WHERE em.avance IN ('verificado', 'identificado')
        UNION ALL
        -- Dirección propia: calle, número y división
        SELECT 'direccion', d.id, 'direccion_propia',
               d.calle || ' ' || d.numero || ', ' || g.nombre,
               (em.avance = 'verificado'),
               CASE WHEN em.avance = 'verificado' THEN 'Sitio oficial de la empresa'
                    ELSE 'Google Maps' END,
               'sitio_oficial', 7
        FROM empresa em
        JOIN direccion d           ON d.empresa_id = em.id AND d.tipo = 'propia'
        JOIN division_geografica g ON g.id = d.division_id
        WHERE em.avance IN ('verificado', 'identificado')
        UNION ALL
        -- Cada medio de contacto activo, válido o no
        SELECT 'medio', m.id, 'valor', m.valor,
               (em.avance = 'verificado' AND m.valido),
               CASE WHEN em.avance = 'identificado' THEN 'Google Maps'
                    WHEN m.valido THEN 'Sitio oficial de la empresa'
                    ELSE 'Directorios comerciales' END,
               m.tipo_evidencia,
               CASE WHEN m.tipo_evidencia = 'respondio' THEN 2 ELSE 7 END
        FROM empresa em
        JOIN medio_contacto m ON m.empresa_id = em.id AND m.activo
        WHERE em.avance IN ('verificado', 'identificado')
     ) AS x
JOIN fuente f ON f.nombre = x.fuente
CROSS JOIN usuario u
WHERE u.usuario_acceso = 'gerente1';

-- ---------------------------------------------------------------------
-- 5. Consumos estimados y modalidades de abastecimiento
-- ---------------------------------------------------------------------

-- Consumos estimados por gerente1, en t/mes, como valor puntual (mínimo igual al máximo).
-- Épsilon no tiene consumo: su volumen abastecible queda sin determinar.
INSERT INTO consumo_producto (empresa_id, producto_id, tipo, consumo_min, consumo_max, unidad,
                              estimado_por, metodo_estimacion, fecha_estimacion)
SELECT em.id, pr.id, 'estimado', v.toneladas, v.toneladas, 't',
       u.id, 'Conocimiento del negocio (dato de demostración)', current_date - 10
FROM (VALUES
        ('Panadería Alfa (demo)',    'Harina', 10.0),
        ('Panadería Alfa (demo)',    'Azúcar',  2.0),
        ('Panadería Beta (demo)',    'Harina',  9.0),
        ('Panadería Beta (demo)',    'Azúcar',  2.0),
        ('Panadería Gamma (demo)',   'Harina',  5.0),
        ('Panadería Gamma (demo)',   'Azúcar',  2.0),
        ('Panadería Delta (demo)',   'Harina', 12.0),
        ('Panadería Delta (demo)',   'Azúcar',  3.0),
        ('Panadería Zeta (demo)',    'Harina',  6.0),
        ('Panadería Zeta (demo)',    'Azúcar',  1.0),
        ('Panadería Eta (demo)',     'Harina',  3.0),
        ('Panadería Eta (demo)',     'Azúcar',  1.0),
        ('Panadería Theta (demo)',   'Harina',  8.0),
        ('Panadería Theta (demo)',   'Azúcar',  1.0),
        ('Panadería Iota (demo)',    'Harina',  6.0),
        ('Confitería Kappa (demo)',  'Harina',  4.0),
        ('Confitería Kappa (demo)',  'Azúcar',  2.0),
        ('Confitería Lambda (demo)', 'Azúcar',  1.5)
     ) AS v (empresa, producto, toneladas)
JOIN empresa em   ON coalesce(em.nombre_comercial, em.razon_social) = v.empresa
JOIN producto pr  ON pr.nombre = v.producto
CROSS JOIN usuario u
WHERE u.usuario_acceso = 'gerente1';

-- Modalidad de abastecimiento por conocimiento del negocio. Delta compra todo directo
-- (volumen abastecible cero conocido). El azúcar de Gamma no tiene fila: queda sin determinar.
INSERT INTO info_producto (empresa_id, producto_id, modalidad, origen_modalidad)
SELECT em.id, pr.id, v.modalidad, 'conocimiento'
FROM (VALUES
        ('Panadería Alfa (demo)',    'Harina', 'distribuidor'),
        ('Panadería Alfa (demo)',    'Azúcar', 'distribuidor'),
        ('Panadería Beta (demo)',    'Harina', 'distribuidor'),
        ('Panadería Beta (demo)',    'Azúcar', 'distribuidor'),
        ('Panadería Gamma (demo)',   'Harina', 'distribuidor'),
        ('Panadería Delta (demo)',   'Harina', 'directo'),
        ('Panadería Delta (demo)',   'Azúcar', 'directo'),
        ('Panadería Zeta (demo)',    'Harina', 'distribuidor'),
        ('Panadería Zeta (demo)',    'Azúcar', 'distribuidor'),
        ('Panadería Eta (demo)',     'Harina', 'distribuidor'),
        ('Panadería Eta (demo)',     'Azúcar', 'distribuidor'),
        ('Panadería Theta (demo)',   'Harina', 'distribuidor'),
        ('Panadería Theta (demo)',   'Azúcar', 'distribuidor'),
        ('Panadería Iota (demo)',    'Harina', 'distribuidor'),
        ('Confitería Kappa (demo)',  'Harina', 'distribuidor'),
        ('Confitería Kappa (demo)',  'Azúcar', 'distribuidor'),
        ('Confitería Lambda (demo)', 'Azúcar', 'distribuidor')
     ) AS v (empresa, producto, modalidad)
JOIN empresa em  ON coalesce(em.nombre_comercial, em.razon_social) = v.empresa
JOIN producto pr ON pr.nombre = v.producto;

-- ---------------------------------------------------------------------
-- 6. Interacciones
-- ---------------------------------------------------------------------

-- Alfa queda Contactado, Beta e Iota En intentos, las demás Sin contactar.
-- logro_comunicacion se copia del atributo del resultado, como hará la aplicación.
INSERT INTO interaccion (empresa_id, persona_id, medio_id, proposito, resultado,
                         logro_comunicacion, observacion, fecha, usuario_id)
SELECT em.id, p.id, m.id, 'relevar', v.resultado,
       (v.resultado = 'hablo_con_empresa'), v.observacion,
       now() - make_interval(days => v.dias), u.id
FROM (VALUES
        ('Panadería Alfa (demo)',  NULL::text,             '+54 11 0000-0001', 'sin_respuesta',     NULL::text,                             4, 'gerente1'),
        ('Panadería Alfa (demo)',  'Encargado de compras', '+54 11 0000-0001', 'hablo_con_empresa', 'Quedamos en mandarle una muestra.',     2, 'gerente1'),
        ('Panadería Beta (demo)',  NULL,                   '+54 11 0000-0002', 'sin_respuesta',     NULL,                                   5, 'gerente2'),
        ('Panadería Beta (demo)',  NULL,                   '+54 11 0000-0002', 'sin_respuesta',     NULL,                                   3, 'gerente2'),
        ('Panadería Iota (demo)',  NULL,                   '+54 11 0000-0009', 'sin_respuesta',     NULL,                                  20, 'gerente1'),
        ('Panadería Iota (demo)',  NULL,                   '+54 11 0000-0009', 'sin_respuesta',     NULL,                                  15, 'gerente1'),
        ('Panadería Iota (demo)',  NULL,                   '+54 11 0000-0009', 'sin_respuesta',     'Tres intentos sin respuesta.',         10, 'gerente1')
     ) AS v (empresa, cargo, medio, resultado, observacion, dias, usuario)
JOIN empresa em        ON coalesce(em.nombre_comercial, em.razon_social) = v.empresa
JOIN medio_contacto m  ON m.empresa_id = em.id AND m.valor = v.medio
JOIN usuario u         ON u.usuario_acceso = v.usuario
LEFT JOIN persona_contacto p ON p.empresa_id = em.id AND p.cargo = v.cargo;

-- En la interacción en la que se habló con Alfa: disposición y una solicitud, sin oferta.
INSERT INTO interaccion_marca (interaccion_id, grupo, valor)
SELECT i.id, v.grupo, v.valor
FROM (VALUES
        ('disposicion', 'dispuesta'),
        ('solicitud',   'muestra')
     ) AS v (grupo, valor)
CROSS JOIN interaccion i
JOIN empresa em ON em.id = i.empresa_id
WHERE em.nombre_comercial = 'Panadería Alfa (demo)'
  AND i.resultado = 'hablo_con_empresa';

COMMIT;
