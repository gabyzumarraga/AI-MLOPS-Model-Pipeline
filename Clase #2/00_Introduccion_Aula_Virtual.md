# Semana 2 - Del pipeline reproducible al servicio de inferencia
Fecha: 5 de diciembre de 2026 | Duración: 4 horas

Durante esta semana transformaremos el modelo seleccionado en la semana anterior en un servicio de inferencia versionado y portable. Trabajaremos con el mismo caso de Customer Churn, sin volver a entrenar el modelo.

## Contenidos
- Versionamiento de datos, código, modelos y dependencias; Git, DVC y MLflow Model Registry.
- Linaje, integridad, gobernanza y cumplimiento.
- Contratos de entrada y salida, FastAPI y validación de solicitudes.
- Contenedores Docker, configuración y pruebas de inferencia.

## Actividad práctica
Recuperaremos los artefactos de la semana 1, registraremos una versión del modelo, construiremos una API y verificaremos su funcionamiento local y en Docker.

## Taller 2 (25%)
Cada estudiante continuará su proyecto del Taller 1, versionará sus datos y modelo e implementará un servicio de inferencia con FastAPI y Docker, documentando su trazabilidad y funcionamiento.

## Resultado esperado
Un servicio reproducible, con contrato explícito, versión identificable y evidencias de funcionamiento, listo para CI/CD y despliegue en la nube en la semana 3.
