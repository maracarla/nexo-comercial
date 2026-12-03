-- Resultado esperado (al ejecutar el archivo completo): las 26 tablas del modelo
-- aprobado creadas en la rama, o ninguna si alguna instrucción falla.
-- =====================================================================
-- 001_crear_tablas.sql
-- Crea la estructura completa del modelo de datos aprobado
-- (ejercicios/u4/tp/diseno/datos_y_persistencia.md, v3.2, en el repositorio del curso).
--
-- Cómo se aplica: primero en la rama desarrollo, comprobado, el mismo
-- archivo en production, desde el SQL Editor de Neon. Registro en db/README.md.
-- Una vez aplicado en production no se modifica: toda corrección va en un archivo nuevo.
--
-- Orden: las tablas van por niveles de dependencia, cada una se crea
-- después de las tablas a las que apuntan sus claves foráneas.
-- Valores de lista: códigos en minúscula, sin tildes, la pantalla los traduce.
-- Ninguna clave foránea borra en cascada: el modelo no borra datos.
-- Columnas de seguimiento: todas las tablas tienen fecha_alta y fecha_actualizacion,
-- las que pueden dejar de usarse tienen además activo (baja lógica).
-- =====================================================================

BEGIN;

-- Búsqueda tolerante a errores de tipeo (similitud por trigramas).
-- La usan los índices de búsqueda por nombre y dirección de la pantalla 1.
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Completa fecha_actualizacion con la fecha y hora actual cada vez que se modifica
-- una fila. Cada tabla la usa con su propio trigger, definido después de la tabla.
-- Así la fecha no depende de que cada consulta se acuerde de actualizarla.
CREATE FUNCTION set_fecha_actualizacion() RETURNS trigger AS $$
BEGIN
    NEW.fecha_actualizacion := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Resultado esperado: 7 tablas creadas, sin filas, cada una con su trigger
-- de fecha_actualizacion.
-- =====================================================================
-- Nivel 0: tablas que no apuntan a ninguna otra
-- =====================================================================

-- Persona que usa el sistema. No se borra: se desactiva.
CREATE TABLE usuario (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    nombre               text        NOT NULL,              -- nombre de la persona
    activo               boolean     NOT NULL DEFAULT true, -- falso: desactivado (no se borra)
    fecha_alta           timestamptz NOT NULL DEFAULT now(),-- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now() -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_usuario_fecha_actualizacion
    BEFORE UPDATE ON usuario FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Conjunto de tareas que se asigna a los usuarios (Administrador, Gerente,
-- Asistente, Consulta). Sin lista fija: se pueden sumar roles sin cambiar la estructura.
CREATE TABLE rol (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    nombre               text        NOT NULL,              -- nombre del rol
    activo               boolean     NOT NULL DEFAULT true, -- falso: el rol ya no se usa
    fecha_alta           timestamptz NOT NULL DEFAULT now(),-- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now() -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_rol_fecha_actualizacion
    BEFORE UPDATE ON rol FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Agrupación de divisiones geográficas que define el Gerente (por ejemplo, "Zona Norte").
-- Se usa en los criterios de alta y en los estratos.
CREATE TABLE zona_comercial (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    nombre               text        NOT NULL,              -- nombre de la zona
    activa               boolean     NOT NULL DEFAULT true, -- falso: la zona ya no se usa
    fecha_alta           timestamptz NOT NULL DEFAULT now(),-- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now() -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_zona_comercial_fecha_actualizacion
    BEFORE UPDATE ON zona_comercial FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Lo que produce una empresa y le genera necesidad de azúcar o harina
-- (panadería, confitería, chocolatería). Cuáles son "de interés" lo dice el criterio de alta.
CREATE TABLE actividad_productiva (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    nombre               text        NOT NULL,              -- nombre de la actividad
    activo               boolean     NOT NULL DEFAULT true, -- falso: la actividad ya no se usa
    fecha_alta           timestamptz NOT NULL DEFAULT now(),-- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now() -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_actividad_productiva_fecha_actualizacion
    BEFORE UPDATE ON actividad_productiva FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Producto que ofrece la distribuidora (azúcar, harina).
CREATE TABLE producto (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    nombre               text        NOT NULL,              -- nombre del producto
    unidad_base          text        NOT NULL,              -- unidad en la que se calcula la demanda (t por mes)
    activo               boolean     NOT NULL DEFAULT true, -- falso: el producto ya no se ofrece
    fecha_alta           timestamptz NOT NULL DEFAULT now(),-- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now() -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_producto_fecha_actualizacion
    BEFORE UPDATE ON producto FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Cada versión de la regla que define qué empresas entran al estudio.
-- Cada empresa conserva la versión con la que entró, aunque después cambie.
-- Sin baja lógica: una versión la reemplaza la siguiente.
CREATE TABLE criterio_alta (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    version              integer     NOT NULL,              -- número de versión del criterio
    vigente_desde        date        NOT NULL,              -- desde cuándo rige esta versión
    definicion           jsonb       NOT NULL,              -- país, actividades y zonas de interés
    fecha_alta           timestamptz NOT NULL DEFAULT now(),-- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now() -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_criterio_alta_fecha_actualizacion
    BEFORE UPDATE ON criterio_alta FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Parámetros del estudio y del sistema (umbral, rango, referencia de volumen,
-- listas configurables). Una fila por parámetro, las listas van como JSON en el valor.
-- Sin baja lógica: se cambia el valor.
CREATE TABLE configuracion (
    clave                text        PRIMARY KEY,           -- nombre del parámetro
    valor                text        NOT NULL,              -- valor del parámetro (texto o JSON)
    fecha_alta           timestamptz NOT NULL DEFAULT now(),-- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now() -- cuándo se cambió el valor por última vez
);
CREATE TRIGGER trg_configuracion_fecha_actualizacion
    BEFORE UPDATE ON configuracion FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();


-- Resultado esperado: 5 tablas más creadas (12 en total), sin filas, cada una
-- con su trigger de fecha_actualizacion.
-- =====================================================================
-- Nivel 1: dependen solo de tablas del nivel 0
-- =====================================================================

-- Qué roles tiene cada usuario. Un usuario puede tener varios.
CREATE TABLE usuario_rol (
    usuario_id           integer     NOT NULL REFERENCES usuario (id), -- el usuario
    rol_id               integer     NOT NULL REFERENCES rol (id),     -- el rol asignado
    activo               boolean     NOT NULL DEFAULT true,  -- falso: el rol ya no está asignado
    fecha_alta           timestamptz NOT NULL DEFAULT now(), -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now(), -- cuándo se modificó por última vez
    PRIMARY KEY (usuario_id, rol_id)                         -- el mismo rol, una sola vez por usuario
);
CREATE TRIGGER trg_usuario_rol_fecha_actualizacion
    BEFORE UPDATE ON usuario_rol FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Origen de registros de empresas (por ejemplo, la cartera previa del ingenio).
-- La configura el Administrador y la aprueba el Gerente: sin aprobación no se usa.
CREATE TABLE fuente (
    id                      integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    nombre                  text        NOT NULL,                  -- nombre de la fuente
    tipo                    text        NOT NULL
        CHECK (tipo IN ('propia', 'externa')),                     -- propia o externa
    forma_acceso            text        NOT NULL
        CHECK (forma_acceso IN ('api', 'datos_abiertos', 'manual', 'extraccion', 'archivo')),
                                                                   -- cómo se obtienen los registros
    condiciones_uso         text,                                  -- condiciones de uso revisadas
    costo                   text,                                  -- costo de uso, si tiene
    tiene_datos_personales  boolean     NOT NULL,                  -- si trae datos de personas (sin valor por defecto: hay que decirlo)
    aprobada_por            integer     REFERENCES usuario (id),   -- quién la aprobó, nulo: todavía sin aprobar
    aprobada_en             date,                                  -- cuándo se aprobó
    activa                  boolean     NOT NULL DEFAULT false,    -- verdadero: se puede usar, nace inactiva hasta aprobarla
    fecha_alta              timestamptz NOT NULL DEFAULT now(),    -- cuándo se creó la fila
    fecha_actualizacion     timestamptz NOT NULL DEFAULT now(),    -- cuándo se modificó por última vez
    CHECK ((aprobada_por IS NULL) = (aprobada_en IS NULL))         -- quién y cuándo se cargan juntos
);
CREATE TRIGGER trg_fuente_fecha_actualizacion
    BEFORE UPDATE ON fuente FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Unidad territorial oficial donde está una dirección (partido, comuna, localidad o barrio).
-- Viene de un catálogo de referencia, el Gerente la asigna a una zona comercial.
CREATE TABLE division_geografica (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    pais                 text        NOT NULL,                        -- país de la división
    nombre               text        NOT NULL,                        -- nombre oficial
    zona_id              integer     REFERENCES zona_comercial (id),  -- zona asignada, nulo: todavía sin zona
    activo               boolean     NOT NULL DEFAULT true,           -- falso: la división ya no se usa
    fecha_alta           timestamptz NOT NULL DEFAULT now(),          -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now()           -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_division_geografica_fecha_actualizacion
    BEFORE UPDATE ON division_geografica FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Grupo de empresas definido por una actividad productiva y una zona comercial,
-- con la cantidad de empresas relevadas que el Gerente se propone alcanzar.
CREATE TABLE estrato (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    actividad_id         integer     NOT NULL REFERENCES actividad_productiva (id), -- actividad del estrato
    zona_id              integer     NOT NULL REFERENCES zona_comercial (id),       -- zona del estrato
    meta                 integer,                                 -- empresas relevadas a alcanzar, nulo: sin meta
    activo               boolean     NOT NULL DEFAULT true,       -- falso: el estrato ya no se usa
    fecha_alta           timestamptz NOT NULL DEFAULT now(),      -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now(),      -- cuándo se modificó por última vez
    UNIQUE (actividad_id, zona_id)                                -- un solo estrato por actividad y zona
);
CREATE TRIGGER trg_estrato_fecha_actualizacion
    BEFORE UPDATE ON estrato FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Quién hizo qué y cuándo sobre los datos del negocio. Solo se agregan filas.
-- Guarda identificadores, nunca datos personales.
CREATE TABLE auditoria (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    usuario_id           integer     NOT NULL REFERENCES usuario (id), -- quién hizo la acción
    accion               text        NOT NULL,                -- qué hizo (por ejemplo, alta, verificacion, descarte)
    entidad              text        NOT NULL,                -- sobre qué tipo de registro (por ejemplo, empresa)
    entidad_id           integer,                             -- sobre qué registro, nulo si la acción no es sobre uno solo
    motivo               text,                                -- por qué, cuando la acción lo pide
    fecha_alta           timestamptz NOT NULL DEFAULT now(),  -- cuándo ocurrió la acción
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now()   -- igual a fecha_alta: la auditoría no se modifica
);
CREATE TRIGGER trg_auditoria_fecha_actualizacion
    BEFORE UPDATE ON auditoria FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();    


-- Resultado esperado: 2 tablas más creadas (14 en total), sin filas, cada una
-- con su trigger de fecha_actualizacion.
-- =====================================================================
-- Nivel 2: dependen de tablas de los niveles 0 y 1
-- =====================================================================

-- La empresa compradora: la unidad de análisis de la investigación.
-- Sin baja lógica: su avance (descartado) o la unión a otra empresa cumplen esa función.
CREATE TABLE empresa (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    nombre_comercial     text,                                   -- nombre con el que opera
    razon_social         text,                                   -- nombre legal, no se copia en el comercial
    cuit                 text        UNIQUE
        CHECK (cuit ~ '^[0-9]{11}$'),                            -- 11 dígitos sin guiones, único si existe
                                                                 -- (el dígito verificador lo valida la aplicación)
    avance               text        NOT NULL DEFAULT 'identificado'
        CHECK (avance IN ('identificado', 'verificado', 'relevado', 'descartado')),
                                                                 -- hasta dónde llegó la investigación
    motivo_descarte      text
        CHECK (motivo_descarte IN ('no_existe', 'sin_actividad_de_interes')),
                                                                 -- por qué se descartó, solo si está descartada
    no_contactable       boolean     NOT NULL DEFAULT false,     -- lo marca el Gerente al agotar los medios
    excluida             boolean     NOT NULL DEFAULT false,     -- verdadero: no se la contacta por ningún canal
    motivo_exclusion     text,                                   -- por qué se excluyó, solo si está excluida
    fecha_exclusion      date,                                   -- cuándo se excluyó, solo si está excluida
    origen_alta          text        NOT NULL
        CHECK (origen_alta IN ('desde_fuentes', 'manual')),      -- cómo entró al estudio
    fuente_alta_id       integer     REFERENCES fuente (id),     -- por qué fuente entró, si fue desde fuentes
    criterio_alta_id     integer     NOT NULL REFERENCES criterio_alta (id), -- criterio vigente al darla de alta
    cantidad_locales     integer,                                -- cantidad aproximada de locales o sucursales
    unida_a_id           integer     REFERENCES empresa (id),    -- si era un duplicado, la empresa a la que se unió
    fecha_alta           timestamptz NOT NULL DEFAULT now(),     -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now(),     -- cuándo se modificó por última vez
    CHECK (nombre_comercial IS NOT NULL OR razon_social IS NOT NULL), -- al menos uno de los dos nombres
    CHECK ((avance = 'descartado') = (motivo_descarte IS NOT NULL)),  -- motivo solo y siempre si está descartada
    CHECK (excluida = (motivo_exclusion IS NOT NULL AND fecha_exclusion IS NOT NULL)),
                                                                 -- motivo y fecha solo y siempre si está excluida
    CHECK (origen_alta <> 'desde_fuentes' OR fuente_alta_id IS NOT NULL)
                                                                 -- si entró desde fuentes, se sabe cuál
);
CREATE TRIGGER trg_empresa_fecha_actualizacion
    BEFORE UPDATE ON empresa FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Cada corrida de un proceso automático (por ejemplo, un alta desde fuentes).
-- Sin circuito en la Entrega 2: queda vacía.
CREATE TABLE ejecucion_proceso (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    proceso              text        NOT NULL,                   -- qué proceso corrió
    fuente_id            integer     REFERENCES fuente (id),     -- fuente que usó, si usó una
    inicio               timestamptz NOT NULL,                   -- cuándo empezó
    fin                  timestamptz,                            -- cuándo terminó, nulo mientras corre
    estado               text        NOT NULL
        CHECK (estado IN ('en_curso', 'finalizada', 'fallida', 'pausada')), -- cómo terminó o en qué está
    errores              text,                                   -- errores registrados
    volumen              integer,                                -- cantidad de registros procesados
    llamadas_ia          integer,                                -- llamadas a la IA
    costo_ia             numeric(10,4),                          -- costo de uso de la IA, en dólares
    fecha_alta           timestamptz NOT NULL DEFAULT now(),     -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now()      -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_ejecucion_proceso_fecha_actualizacion
    BEFORE UPDATE ON ejecucion_proceso FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();    


-- Resultado esperado: 5 tablas más creadas (19 en total), sin filas, cada una
-- con su trigger de fecha_actualizacion.
-- =====================================================================
-- Nivel 3: dependen de empresa (y de tablas anteriores)
-- =====================================================================

-- Dirección propia de la empresa (prueba que existe) y direcciones de entrega
-- (definen la zona). La propia es una sola y se actualiza en el lugar, su historial
-- queda en dato_controlado.
CREATE TABLE direccion (
    id                   integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    empresa_id           integer       NOT NULL REFERENCES empresa (id), -- empresa a la que pertenece
    tipo                 text          NOT NULL
        CHECK (tipo IN ('propia', 'entrega')),                   -- propia o de entrega
    principal            boolean       NOT NULL DEFAULT false,   -- en las de entrega: si es la principal
    calle                text          NOT NULL,                 -- calle o ruta
    numero               text          NOT NULL,                 -- altura (texto: admite "s/n" o "km 12")
    division_id          integer       NOT NULL REFERENCES division_geografica (id), -- partido, comuna o localidad
    latitud              numeric(9,6),                           -- de Georef o cargada a mano
    longitud             numeric(9,6),                           -- de Georef o cargada a mano
    polo_industrial      text,                                   -- parque o polo industrial, si está en uno
    activo               boolean       NOT NULL DEFAULT true,    -- falso: la dirección ya no se usa
    fecha_alta           timestamptz   NOT NULL DEFAULT now(),   -- cuándo se creó la fila
    fecha_actualizacion  timestamptz   NOT NULL DEFAULT now()    -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_direccion_fecha_actualizacion
    BEFORE UPDATE ON direccion FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Una sola dirección propia activa por empresa.
CREATE UNIQUE INDEX uq_direccion_propia
    ON direccion (empresa_id) WHERE tipo = 'propia' AND activo;
-- Una sola dirección de entrega principal activa por empresa.
CREATE UNIQUE INDEX uq_direccion_entrega_principal
    ON direccion (empresa_id) WHERE tipo = 'entrega' AND principal AND activo;

-- Qué actividades productivas realiza cada empresa y cuál es la principal.
CREATE TABLE empresa_actividad (
    empresa_id           integer     NOT NULL REFERENCES empresa (id),              -- la empresa
    actividad_id         integer     NOT NULL REFERENCES actividad_productiva (id), -- la actividad
    principal            boolean     NOT NULL DEFAULT false,  -- si es la actividad principal
    activo               boolean     NOT NULL DEFAULT true,   -- falso: dejó de realizarla
    fecha_alta           timestamptz NOT NULL DEFAULT now(),  -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now(),  -- cuándo se modificó por última vez
    PRIMARY KEY (empresa_id, actividad_id)                    -- la misma actividad, una sola vez por empresa
);
CREATE TRIGGER trg_empresa_actividad_fecha_actualizacion
    BEFORE UPDATE ON empresa_actividad FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Una sola actividad principal activa por empresa.
CREATE UNIQUE INDEX uq_empresa_actividad_principal
    ON empresa_actividad (empresa_id) WHERE principal AND activo;

-- Quien representa a la empresa en una comunicación. Contiene datos personales.
CREATE TABLE persona_contacto (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    empresa_id           integer     NOT NULL REFERENCES empresa (id), -- empresa a la que representa
    nombre               text,                                 -- nombre (dato personal)
    cargo                text,                                 -- cargo o función
    excluida             boolean     NOT NULL DEFAULT false,   -- verdadero: pidió no ser contactada
    motivo_exclusion     text,                                 -- por qué, solo si está excluida
    fecha_exclusion      date,                                 -- cuándo, solo si está excluida
    activo               boolean     NOT NULL DEFAULT true,    -- falso: ya no está en la empresa
    fecha_alta           timestamptz NOT NULL DEFAULT now(),   -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now(),   -- cuándo se modificó por última vez
    CHECK (nombre IS NOT NULL OR cargo IS NOT NULL),           -- al menos el nombre o el cargo
    CHECK (excluida = (motivo_exclusion IS NOT NULL AND fecha_exclusion IS NOT NULL))
                                                               -- motivo y fecha solo y siempre si está excluida
);
CREATE TRIGGER trg_persona_contacto_fecha_actualizacion
    BEFORE UPDATE ON persona_contacto FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Cómo se abastece la empresa de cada producto. Una fila por empresa y producto.
-- Sin circuito en la Entrega 2 salvo los datos sintéticos (a decidir).
CREATE TABLE info_producto (
    id                   integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    empresa_id           integer       NOT NULL REFERENCES empresa (id),  -- la empresa
    producto_id          integer       NOT NULL REFERENCES producto (id), -- el producto
    especificacion       text,                                 -- especificación técnica requerida
    presentaciones       text,                                 -- bolsa, big bag o granel, puede haber varias
    frecuencia           text,                                 -- frecuencia de compra
    proveedor            text,                                 -- proveedor actual, opcional
    modalidad            text
        CHECK (modalidad IN ('directo', 'distribuidor', 'sin_determinar')), -- cómo compra el producto
    origen_modalidad     text
        CHECK (origen_modalidad IN ('declarado', 'conocimiento', 'inferido')), -- de dónde salió la modalidad
    precio_mercado       numeric(12,2),                        -- lo que paga hoy
    condiciones_pago     text,                                 -- condiciones de pago
    condiciones_entrega  text,                                 -- condiciones de entrega
    fecha_alta           timestamptz   NOT NULL DEFAULT now(), -- cuándo se creó la fila
    fecha_actualizacion  timestamptz   NOT NULL DEFAULT now(), -- cuándo se modificó por última vez
    UNIQUE (empresa_id, producto_id),                          -- una sola fila por empresa y producto
    CHECK ((modalidad IS NULL) = (origen_modalidad IS NULL))   -- si hay modalidad, se sabe de dónde salió
);
CREATE TRIGGER trg_info_producto_fecha_actualizacion
    BEFORE UPDATE ON info_producto FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Lo que trajo una fuente sobre una posible empresa, tal como vino, como evidencia.
-- Sin circuito en la Entrega 2: queda vacía.
CREATE TABLE registro_preliminar (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    fuente_id            integer     NOT NULL REFERENCES fuente (id),  -- de qué fuente vino
    ejecucion_id         integer     REFERENCES ejecucion_proceso (id), -- en qué corrida, si vino de un proceso
    contenido_original   jsonb       NOT NULL,                 -- el registro tal como vino
    fecha                date        NOT NULL,                 -- fecha del registro
    estado               text        NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'incorporado', 'consolidado', 'conservado', 'descartado')),
                                                               -- qué pasó con el registro
    motivo               text,                                 -- por qué quedó conservado o descartado
    empresa_id           integer     REFERENCES empresa (id),  -- empresa en la que se incorporó o consolidó
    fecha_alta           timestamptz NOT NULL DEFAULT now(),   -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now()    -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_registro_preliminar_fecha_actualizacion
    BEFORE UPDATE ON registro_preliminar FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();    


-- Resultado esperado: 1 tabla más creada (20 en total), sin filas, con su trigger
-- de fecha_actualizacion.
-- =====================================================================
-- Nivel 4: depende de empresa y de persona_contacto
-- =====================================================================

-- Teléfono, mail, WhatsApp, web o red. Es de la empresa (persona_id nulo)
-- o de una persona de contacto, en ese caso es un dato personal.
CREATE TABLE medio_contacto (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    empresa_id           integer     NOT NULL REFERENCES empresa (id),   -- empresa a la que corresponde
    persona_id           integer     REFERENCES persona_contacto (id),   -- nulo: medio general de la empresa
    tipo                 text        NOT NULL
        CHECK (tipo IN ('telefono', 'mail', 'whatsapp', 'web', 'red')), -- clase de medio
    valor                text        NOT NULL,                 -- el número, la dirección o el enlace
    valido               boolean     NOT NULL DEFAULT false,   -- verdadero: una persona confirmó que funciona
                                                               -- y le corresponde a la empresa
    tipo_evidencia       text
        CHECK (tipo_evidencia IN ('respondio', 'sitio_oficial', 'fuente_confiable')),
                                                               -- con qué se confirmó
    activo               boolean     NOT NULL DEFAULT true,    -- falso: el medio se dio de baja
    fecha_alta           timestamptz NOT NULL DEFAULT now(),   -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now(),   -- cuándo se modificó por última vez
    CHECK (NOT valido OR tipo_evidencia IS NOT NULL)           -- un medio válido siempre tiene su evidencia
);
CREATE TRIGGER trg_medio_contacto_fecha_actualizacion
    BEFORE UPDATE ON medio_contacto FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();    

-- Resultado esperado: 2 tablas más creadas (22 en total), sin filas, cada una
-- con su trigger de fecha_actualizacion.
-- =====================================================================
-- Nivel 5: dependen de medio_contacto (y de tablas anteriores)
-- =====================================================================

-- Cada intento o intercambio con una empresa, incluidos los intentos sin respuesta.
-- Es historial: no se da de baja, una corrección es una fila nueva.
CREATE TABLE interaccion (
    id                     integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    empresa_id             integer     NOT NULL REFERENCES empresa (id),       -- con qué empresa
    persona_id             integer     REFERENCES persona_contacto (id),       -- con quién, nulo si no se identificó
    medio_id               integer     REFERENCES medio_contacto (id),         -- por qué medio
    proposito              text        NOT NULL,             -- motivo (lista configurable: verificar, relevar, otro)
    resultado              text        NOT NULL,             -- qué ocurrió (lista configurable)
    logro_comunicacion     boolean     NOT NULL,             -- si se habló con alguien de la empresa
    observacion            text,                             -- acciones, compromisos y otros detalles (texto libre)
    fecha                  timestamptz NOT NULL,             -- cuándo ocurrió el contacto
    usuario_id             integer     NOT NULL REFERENCES usuario (id),       -- quién la registró
    incumplimiento         boolean     NOT NULL DEFAULT false, -- verdadero: se usó un medio, persona o empresa bloqueados
    motivo_incumplimiento  text,                             -- por qué, solo si hubo incumplimiento
    fecha_alta             timestamptz NOT NULL DEFAULT now(), -- cuándo se cargó (puede ser después del contacto)
    fecha_actualizacion    timestamptz NOT NULL DEFAULT now(), -- cuándo se modificó por última vez
    CHECK (incumplimiento = (motivo_incumplimiento IS NOT NULL)) -- el motivo, solo y siempre si hubo incumplimiento
);
CREATE TRIGGER trg_interaccion_fecha_actualizacion
    BEFORE UPDATE ON interaccion FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Cada consulta al Registro "No Llame" para un número. Es historial: la vigente
-- es la más reciente (sirve si tiene 30 días o menos).
CREATE TABLE consulta_no_llame (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    medio_id             integer     NOT NULL REFERENCES medio_contacto (id), -- número consultado
    fecha                date        NOT NULL,                 -- cuándo se consultó
    inscripto            boolean     NOT NULL,                 -- si figuraba inscripto
    fecha_alta           timestamptz NOT NULL DEFAULT now(),   -- cuándo se cargó la consulta
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now()    -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_consulta_no_llame_fecha_actualizacion
    BEFORE UPDATE ON consulta_no_llame FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();    

-- Resultado esperado: 2 tablas más creadas (24 en total), sin filas, cada una
-- con su trigger de fecha_actualizacion.
-- =====================================================================
-- Nivel 6: dependen de interaccion (y de tablas anteriores)
-- =====================================================================

-- Disposición, solicitudes y acciones registradas en una interacción.
-- Una fila por valor, si no hubo ninguno, no hay filas. Es historial: no se da de baja.
-- El grupo "accion" queda previsto en la estructura, en la Entrega 2 las acciones
-- van en la observación de la interacción.
CREATE TABLE interaccion_marca (
    interaccion_id       integer     NOT NULL REFERENCES interaccion (id), -- la interacción
    grupo                text        NOT NULL
        CHECK (grupo IN ('disposicion', 'solicitud', 'accion')),   -- a qué grupo pertenece el valor
    valor                text        NOT NULL,                 -- el valor elegido (lista configurable)
    fecha_alta           timestamptz NOT NULL DEFAULT now(),   -- cuándo se creó la fila
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now(),   -- cuándo se modificó por última vez
    PRIMARY KEY (interaccion_id, grupo, valor)                 -- el mismo valor, una sola vez por interacción
);
CREATE TRIGGER trg_interaccion_marca_fecha_actualizacion
    BEFORE UPDATE ON interaccion_marca FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Cada declaración de datos comerciales de una persona de la empresa.
-- Sin circuito en la Entrega 2: queda vacía. Es historial: no se da de baja.
CREATE TABLE relevamiento_comercial (
    id                   integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    empresa_id           integer     NOT NULL REFERENCES empresa (id),       -- la empresa relevada
    interaccion_id       integer     UNIQUE REFERENCES interaccion (id),     -- interacción que lo abrió, nulo si
                                                                             -- se cargó desde la ficha
    informante_id        integer     REFERENCES persona_contacto (id),       -- quién informó
    cargo_informante     text,                                 -- cargo de quien informó, al momento de informar
    fecha                date        NOT NULL,                 -- cuándo se informó
    fecha_alta           timestamptz NOT NULL DEFAULT now(),   -- cuándo se cargó
    fecha_actualizacion  timestamptz NOT NULL DEFAULT now()    -- cuándo se modificó por última vez
);
CREATE TRIGGER trg_relevamiento_comercial_fecha_actualizacion
    BEFORE UPDATE ON relevamiento_comercial FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();    

-- Resultado esperado: 2 tablas más creadas (26 en total), sin filas, cada una
-- con su trigger de fecha_actualizacion.
-- =====================================================================
-- Nivel 7: dependen de relevamiento_comercial (y de tablas anteriores)
-- =====================================================================

-- Consumo mensual de un producto: declarado por la empresa o estimado por la distribuidora.
-- Pueden convivir los dos para el mismo producto. Es historial: una corrección es una
-- fila nueva vigente y la anterior queda no vigente.
CREATE TABLE consumo_producto (
    id                         integer       GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    empresa_id                 integer       NOT NULL REFERENCES empresa (id),  -- la empresa
    producto_id                integer       NOT NULL REFERENCES producto (id), -- el producto
    tipo                       text          NOT NULL
        CHECK (tipo IN ('declarado', 'estimado')),           -- quién dio el valor
    consumo_min                numeric(10,3)
        CHECK (consumo_min >= 0),                            -- mínimo del rango, cero si no consume
    consumo_max                numeric(10,3),                -- máximo, igual al mínimo si es un valor puntual
    unidad                     text,                         -- como se informó: kg, t, bolsas
    situacion                  text
        CHECK (situacion IN ('informado', 'no_consume', 'no_informa', 'no_se_pudo_obtener')),
                                                             -- por qué tiene o no tiene valor (solo declarado)
    relevamiento_comercial_id  integer       REFERENCES relevamiento_comercial (id), -- dónde se declaró
    estimado_por               integer       REFERENCES usuario (id), -- quién lo estimó (solo estimado)
    metodo_estimacion          text,                         -- cómo se estimó (solo estimado)
    fecha_estimacion           date,                         -- cuándo se estimó (solo estimado)
    vigente                    boolean       NOT NULL DEFAULT true, -- falso: reemplazado por una corrección
    fecha_alta                 timestamptz   NOT NULL DEFAULT now(), -- cuándo se creó la fila
    fecha_actualizacion        timestamptz   NOT NULL DEFAULT now(), -- cuándo se modificó por última vez
    -- Valor: mínimo, máximo y unidad van juntos, y el máximo no es menor que el mínimo.
    CHECK ((consumo_min IS NULL) = (consumo_max IS NULL)),
    CHECK ((consumo_min IS NULL) = (unidad IS NULL)),
    CHECK (consumo_max >= consumo_min),
    -- Declarado: con situación y relevamiento, sin datos de estimación.
    CHECK (tipo <> 'declarado' OR (situacion IS NOT NULL AND relevamiento_comercial_id IS NOT NULL
        AND estimado_por IS NULL AND metodo_estimacion IS NULL AND fecha_estimacion IS NULL)),
    -- Estimado: con valor y datos de estimación, sin situación ni relevamiento.
    CHECK (tipo <> 'estimado' OR (consumo_min IS NOT NULL AND estimado_por IS NOT NULL
        AND metodo_estimacion IS NOT NULL AND fecha_estimacion IS NOT NULL
        AND situacion IS NULL AND relevamiento_comercial_id IS NULL)),
    -- Situación: informado lleva valor, no consume es cero, no informa y no se pudo obtener van sin valor.
    CHECK (situacion <> 'informado' OR consumo_min IS NOT NULL),
    CHECK (situacion <> 'no_consume' OR (consumo_min = 0 AND consumo_max = 0)),
    CHECK (situacion NOT IN ('no_informa', 'no_se_pudo_obtener') OR consumo_min IS NULL)
);
CREATE TRIGGER trg_consumo_producto_fecha_actualizacion
    BEFORE UPDATE ON consumo_producto FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Una sola fila vigente por empresa, producto y tipo.
CREATE UNIQUE INDEX uq_consumo_producto_vigente
    ON consumo_producto (empresa_id, producto_id, tipo) WHERE vigente;

-- Calidad e historial de cada dato controlado: valor, origen, estado y verificación.
-- Nunca se edita el valor: un valor nuevo es una fila nueva y la anterior queda no vigente.
CREATE TABLE dato_controlado (
    id                         integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY, -- identificador interno
    entidad                    text        NOT NULL
        CHECK (entidad IN ('empresa', 'direccion', 'medio', 'actividad', 'info_producto')),
                                                             -- a qué tipo de registro pertenece el dato
    entidad_id                 integer     NOT NULL,         -- a qué registro (lo controla la aplicación)
    campo                      text        NOT NULL,         -- qué dato (por ejemplo, existencia)
    valor                      text        NOT NULL,         -- el valor afirmado
    origen                     text        NOT NULL
        CHECK (origen IN ('fuente', 'declarado', 'conocimiento', 'estimado', 'inferido')),
                                                             -- de dónde salió el valor
    estado                     text        NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'confirmado', 'contradictorio', 'desactualizado')),
                                                             -- qué tan comprobado está
    vigente                    boolean     NOT NULL DEFAULT true, -- falso: reemplazado por un valor nuevo
    fecha_verificacion         date,                         -- cuándo se comprobó por última vez
    verificado_por             integer     REFERENCES usuario (id), -- quién lo comprobó
    registrado_por             integer     NOT NULL REFERENCES usuario (id), -- quién cargó o afirmó el valor
    tipo_evidencia             text
        CHECK (tipo_evidencia IN ('respondio', 'sitio_oficial', 'fuente_confiable')),
                                                             -- con qué se comprobó
    fuente_id                  integer     REFERENCES fuente (id), -- de qué fuente vino, si el origen es una fuente
    registro_preliminar_id     integer     REFERENCES registro_preliminar (id),    -- procedencia: registro de una fuente
    relevamiento_comercial_id  integer     REFERENCES relevamiento_comercial (id), -- procedencia: declaración
    fecha_alta                 timestamptz NOT NULL DEFAULT now(), -- cuándo se registró el valor
    fecha_actualizacion        timestamptz NOT NULL DEFAULT now(), -- cuándo cambió su estado o su verificación
    -- Confirmado: siempre con fecha, quién y evidencia.
    CHECK (estado <> 'confirmado' OR (fecha_verificacion IS NOT NULL
        AND verificado_por IS NOT NULL AND tipo_evidencia IS NOT NULL)),
    -- Origen fuente: siempre se sabe cuál.
    CHECK (origen <> 'fuente' OR fuente_id IS NOT NULL)
);
CREATE TRIGGER trg_dato_controlado_fecha_actualizacion
    BEFORE UPDATE ON dato_controlado FOR EACH ROW EXECUTE FUNCTION set_fecha_actualizacion();

-- Una sola fila vigente por registro y dato.
CREATE UNIQUE INDEX uq_dato_controlado_vigente
    ON dato_controlado (entidad, entidad_id, campo) WHERE vigente;    

-- Resultado esperado: índices de búsqueda creados y la transacción confirmada.
-- =====================================================================
-- Índices: solo los que usan las consultas del MVP
-- =====================================================================

-- Búsqueda tolerante a errores por nombre o dirección (pantalla 1).
CREATE INDEX ix_empresa_nombre_comercial_trgm ON empresa USING gin (nombre_comercial gin_trgm_ops);
CREATE INDEX ix_empresa_razon_social_trgm     ON empresa USING gin (razon_social gin_trgm_ops);
CREATE INDEX ix_direccion_calle_trgm          ON direccion USING gin (calle gin_trgm_ops);

-- Armar la ficha de una empresa (pantalla 2): sus direcciones, personas, medios e interacciones.
CREATE INDEX ix_direccion_empresa        ON direccion (empresa_id);
CREATE INDEX ix_persona_contacto_empresa ON persona_contacto (empresa_id);
CREATE INDEX ix_medio_contacto_empresa   ON medio_contacto (empresa_id);
CREATE INDEX ix_interaccion_empresa      ON interaccion (empresa_id);

-- Situación de cada teléfono en el Registro "No Llame" (ficha y lista priorizada).
CREATE INDEX ix_consulta_no_llame_medio  ON consulta_no_llame (medio_id);

-- Consumo de una empresa para priorizar (pantalla 3) y su historial.
CREATE INDEX ix_consumo_producto_empresa ON consumo_producto (empresa_id);

-- Historial de los datos de un registro (verificación y ficha).
CREATE INDEX ix_dato_controlado_entidad  ON dato_controlado (entidad, entidad_id);

COMMIT;