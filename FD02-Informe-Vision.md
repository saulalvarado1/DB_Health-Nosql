<center>

![logo-upt](./media/logo-upt.png)

**UNIVERSIDAD PRIVADA DE TACNA**  
**FACULTAD DE INGENIERÍA**  
**Escuela Profesional de Ingeniería de Sistemas**

# **DOCUMENTO DE VISIÓN (FD02)**
## **DB Health Monitor: Plataforma Multi-Inquilino de Observabilidad Proactiva y Diagnóstico de Salud para Bases de Datos NoSQL (MongoDB y Redis)**

**Curso:** SI-783 Base de Datos II (2026-II)  
**Docente:** Mag. Ing. Patrick Josué Cuadros Quiroga  
**Grupo:** Grupo 3  

**Integrantes:**  
- **ESTEBAN RAMOS, ANA CECILIA** (`2023078688`)  
- **ALVARADO URBANO, SAÚL JOSÉ** (`2023078332`)  

**Tacna – Perú**  
**2026**

</center>

---

## Control de Versiones

| Versión | Hecha por | Revisada por | Aprobada por | Fecha | Motivo |
| :---: | :---: | :---: | :---: | :---: | :--- |
| 1.0 | Grupo 3 (SAJAU / ACER) | Grupo 3 | Docente | 10/12/2026 | Documento de Visión oficial consolidado para DB Health Monitor v1.0 |

---

## 1. Introducción

### 1.1 Propósito
Definir el propósito, posicionamiento, perfiles de usuarios, alcance, restricciones y atributos de calidad de **DB Health Monitor V1.0**, estableciendo una referencia común entre los requerimientos funcionales (FD03-SRS), la arquitectura de software (FD04-SAD) y el sistema desplegado en producción.

### 1.2 Alcance de la Versión 1.0
**Incluido en V1.0:**
- Plataforma web multiusuario con autenticación local (Argon2id + JWT) y federada (Google OAuth 2.0).
- Monitoreo *agentless* y de solo lectura para **MongoDB** (20 métricas) y **Redis** (27 métricas) con intervalo configurable (30 s por defecto).
- Motor determinista de evaluación de salud (**Health Score 0–100**) basado en umbrales configurables por instancia y diagnósticos explicables.
- Historial inmutable con gráficos de tendencia, filtros temporales (`1h`, `6h`, `24h`, `7d`, `all`) y exportación en CSV/JSON.
- Gestión de alertas con deduplicación activa y notificaciones bidireccionales por **Telegram Bot** + creación automática de incidentes en **GitHub Issues**.
- Extensión oficial de **Visual Studio Code** (`db-health-monitor-nosql v1.3.0`) con barra de estado, árbol lateral, gráfica de tendencia, participante `@dbhealth` para Copilot y **Agent Skill** (`.vscode/skills/dbhealth.md`).
- Dashboard de utilización del producto y auditoría global de accesos (`AdminActivityPage` en `/admin/activity`): usuarios activos, pantallas más visitadas, actividad por cuenta, canales (`web`, `vscode`, `telegram`, `api`) y reconstrucción de actividad previa.

**Exclusiones explícitas de V1.0:**
- No monitorea motores SQL relacionales (PostgreSQL se usa exclusivamente como persistencia interna de la plataforma).
- No incluye soporte para Cassandra ni Neo4j.
- No incluye inteligencia artificial predictiva ni ejecución automática de cambios sobre las bases de datos de los usuarios.

---

## 2. Posicionamiento

### 2.1 Oportunidad y Comparativa de Mercado

| Criterio | Datadog / New Relic (SaaS) | Prometheus + Grafana | **DB Health Monitor (v1.0)** |
| :--- | :--- | :--- | :--- |
| **Instalación en servidor cliente** | Requiere agente residente | Requiere exporters por motor | **100 % Agentless (solo URI read-only)** |
| **Diagnóstico inmediato** | Dashboards complejos | Requiere PromQL y alertas manuales | **Health Score determinista 0–100 en 3 s** |
| **Integración IDE / ChatOps** | Limitada o de pago extra | Externa (Alertmanager) | **Extensión VS Code + `@dbhealth` + Telegram + GitHub Issues** |
| **Costo mensual estimado** | US\$ 150 – 300+ / mes | Infraestructura + mantenimiento | **~US\$ 6 – 20.43 / mes (autoalojable)** |

### 2.2 Declaración del Problema

| Elemento | Definición |
| :--- | :--- |
| **El problema de** | Caídas silenciosas, saturación de memoria/conexiones y comandos bloqueantes en instancias MongoDB y Redis sin visibilidad oportuna ni integración con el entorno del desarrollador. |
| **Afecta a** | DBAs, ingenieros DevOps, desarrolladores backend y equipos académicos/PYMEs que administran bases NoSQL en la nube o en servidores propios. |
| **Cuyo impacto es** | Degradación de aplicaciones en producción, tiempos elevados de detección (MTTD), pérdida de sesiones/caché y dependencia de herramientas costosas o complejas. |
| **Una solución exitosa** | Supervisa de forma no invasiva cada 30 s, consolida 47 métricas en un puntaje claro de 0 a 100, cifra credenciales con Fernet y notifica inmediatamente en Web, Telegram, GitHub y VS Code. |

---

## 3. Descripción de Interesados y Usuarios

| Perfil | Responsabilidad Principal | Necesidades Clave |
| :--- | :--- | :--- |
| **DBA / Ingeniero DevOps** | Registrar instancias, definir umbrales críticos, diagnosticar degradaciones y responder incidentes. | Visibilidad de 47 métricas, alertas sin duplicados en Telegram, exportación de reportes CSV/JSON. |
| **Desarrollador Backend (VS Code)** | Consultar el estado de salud mientras programa sin salir del editor. | Status Bar, árbol lateral, gráfica de tendencia y consultas en lenguaje natural con `@dbhealth`. |
| **Administrador de Plataforma** | Supervisar adopción, sesiones y trazabilidad operativa del sistema. | Panel de actividad administrativa con auditoría de accesos, canales (`web`, `vscode`, `telegram`) y resultados. |
| **Evaluador / Docente** | Verificar el rigor de ingeniería de bases de datos, arquitectura, seguridad y pruebas. | Esquema 3FN documentado, CI/CD, IaC Terraform, Liquibase, DRP y evidencias reproducibles. |

---

## 4. Capacidades Principales y Rangos de Calidad

| Código | Capacidad / Atributo | Meta Medible |
| :---: | :--- | :--- |
| **CP-01** | Monitoreo periódico sin agentes | Recolección cada 30 s (configurable 10–86 400 s) con timeouts acotados (5 s). |
| **CP-02** | Evaluación determinista de salud | Score `0–100` (`healthy >= 80`, `warning 50–79`, `critical < 50`) con penalizaciones reproducibles. |
| **CP-03** | Aislamiento multiusuario y Zero-Trust | 100 % consultas filtradas por `owner_id`, credenciales Fernet, Argon2id, bloqueo SSRF/`unix://`. |
| **CP-04** | Integraciones proactivas | Entrega de alertas en Telegram con botones interactivos, tickets en GitHub Issues y telemetría en VS Code. |
| **CP-05** | Disponibilidad y recuperación (DRP) | Respaldos `pg_dump -Fc` con SHA-256 y restauración verificada en **< 5 segundos**. |

---

## 5. Restricciones y Conclusiones

- **Restricciones:** Arquitectura de monolito modular (sin microservicios); operaciones estrictamente de solo lectura sobre las instancias monitoreadas; persistencia de plataforma exclusivamente en PostgreSQL en 3FN.
- **Conclusión:** La visión establece un producto acotado, seguro, verificable y desplegado en producción (`https://dbhealth.alvarado1.tech`), que sirve como base directa para los requerimientos detallados en [FD03-Informe-SRS.md](FD03-Informe-SRS.md) y la arquitectura en [FD04-Informe-SAD.md](FD04-Informe-SAD.md).
