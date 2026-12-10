-- =========================================================================
-- ARCHIVO: proyecto.sql
-- DESCRIPCIÓN: Estructura de la base de datos 'Proyecto' en MySQL/MariaDB.
-- PARTES IMPORTANTES:
--   - Tabla 'usuarios': Incluye columna 'foto_perfil' para vincular archivos de static/perfiles/.
--   - Tabla 'pacientes': Incluye campos clínicos ('tipo_sangre', 'genero', 'enfermedades', 'estado_mental').
--   - Tabla 'citas': Incluye campo 'motivo' para registro manual completo.
-- =========================================================================

CREATE DATABASE IF NOT EXISTS `Proyecto` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `Proyecto`;

CREATE TABLE IF NOT EXISTS `roles` (
  `id_rol` INT(11) NOT NULL AUTO_INCREMENT,
  `nombre` VARCHAR(50) NOT NULL,
  PRIMARY KEY (`id_rol`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO `roles` (`id_rol`, `nombre`) VALUES
(1, 'Administrador'),
(2, 'Usuario')
ON DUPLICATE KEY UPDATE nombre=VALUES(nombre);

CREATE TABLE IF NOT EXISTS `usuarios` (
  `id` INT(11) NOT NULL AUTO_INCREMENT,
  `nombre` VARCHAR(100) NOT NULL,
  `apellido_p` VARCHAR(100) NOT NULL,
  `apellido_m` VARCHAR(100) NOT NULL,
  `correo` VARCHAR(120) NOT NULL UNIQUE,
  `password` VARCHAR(255) NOT NULL,
  `especialidad` VARCHAR(120) DEFAULT 'Psicología Clínica',
  `foto_perfil` VARCHAR(255) DEFAULT 'default_perfil.png',
  `id_rol` INT(11) NOT NULL DEFAULT 2,
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_usuario_rol` FOREIGN KEY (`id_rol`) REFERENCES `roles` (`id_rol`) ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `pacientes` (
  `id` INT(11) NOT NULL AUTO_INCREMENT,
  `nombre` VARCHAR(150) NOT NULL,
  `edad` INT(3) NOT NULL,
  `correo` VARCHAR(120) NOT NULL,
  `tipo_sangre` VARCHAR(10) DEFAULT 'O+',
  `genero` VARCHAR(30) DEFAULT 'No especificado',
  `enfermedades` VARCHAR(255) DEFAULT 'Ninguna registrada',
  `estado_mental` ENUM('Estable', 'Inestable') NOT NULL DEFAULT 'Estable',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO `pacientes` (`nombre`, `edad`, `correo`, `tipo_sangre`, `genero`, `enfermedades`, `estado_mental`) VALUES
('Ricardo Milos', 34, 'ricardo.milos@correo.com', 'O+', 'Masculino', 'Ninguna registrada', 'Estable'),
('Peter Parker', 25, 'peter.parker@correo.com', 'A-', 'Masculino', 'Estrés postraumático leve', 'Estable'),
('Betty Buu', 28, 'betty.buu@correo.com', 'B+', 'Femenino', 'Ansiedad generalizada', 'Inestable'),
('Sofía Torres Vega', 36, 'sofia.torres@correo.com', 'AB+', 'Femenino', 'Migraña tensional', 'Estable'),
('Juan Pérez López', 34, 'juan.perez@correo.com', 'O-', 'Masculino', 'Insomnio crónico', 'Inestable');

CREATE TABLE IF NOT EXISTS `citas` (
  `id` INT(11) NOT NULL AUTO_INCREMENT,
  `id_paciente` INT(11) NOT NULL,
  `fecha` DATE NOT NULL,
  `hora` VARCHAR(20) NOT NULL,
  `motivo` VARCHAR(255) DEFAULT 'Consulta general',
  `estado` ENUM('Pendiente', 'Confirmado') NOT NULL DEFAULT 'Pendiente',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_cita_paciente` FOREIGN KEY (`id_paciente`) REFERENCES `pacientes` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO `citas` (`id_paciente`, `fecha`, `hora`, `motivo`, `estado`) VALUES
(1, CURDATE(), '08:00', 'Sesión de seguimiento', 'Confirmado'),
(2, CURDATE(), '10:00', 'Evaluación inicial', 'Pendiente'),
(3, DATE_ADD(CURDATE(), INTERVAL 1 DAY), '11:00', 'Terapia cognitivo-conductual', 'Confirmado');

CREATE TABLE IF NOT EXISTS `consultas` (
  `id` INT(11) NOT NULL AUTO_INCREMENT,
  `id_paciente` INT(11) NOT NULL,
  `fecha` DATE NOT NULL,
  `tipo` ENUM('nota', 'evaluacion') NOT NULL DEFAULT 'nota',
  `contenido` TEXT NOT NULL,
  `estado_emocional` VARCHAR(50) DEFAULT 'Feliz',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_consulta_paciente` FOREIGN KEY (`id_paciente`) REFERENCES `pacientes` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO `consultas` (`id_paciente`, `fecha`, `tipo`, `contenido`, `estado_emocional`) VALUES
(4, '2026-10-01', 'nota', 'Sesión inicial de diagnóstico y encuadre terapéutico.', 'Ansioso'),
(4, '2026-10-06', 'nota', 'Seguimiento de técnicas de respiración y manejo de ansiedad.', 'Estresado'),
(4, '2026-10-10', 'evaluacion', 'Evaluación cognitivo-conductual con evolución favorable.', 'Feliz');
