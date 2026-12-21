# Ficha del modelo: detección de fraude

## Identificación y responsable

- **Modelo:** XGBClassifier entrenado con SMOTE y preprocesamiento serializado para inferencia.
- **Registro:** `models:/DS-Fraud-Detection-Deber_2/1` (alias `candidate`).
- **Run de origen:** `f0d0f3b6384e47b897ada580c8c650dc` (`XGB-SMOTE`).
- **Commit registrado en el manifiesto:** `aa5058e581c3600fa19d6f6d3ca57d792f9b9d3b`.
- **SHA-256 del artefacto del modelo:** `b00cd0fd07978233afc56aa532a83a0eccd394369ab37475732a16e745e1463c`.
- **Manifiesto de release:** [release/DS-Fraud-Detection-Deber_2/v1/manifest.json](./release/DS-Fraud-Detection-Deber_2/v1/manifest.json).
- **Responsable y aprobación:** no se registra un aprobador institucional en esta entrega.

## Finalidad y usos excluidos

El modelo es un artefacto académico para experimentar con detección de fraude en datos sintéticos. No está aprobado para producción. No debe usarse para bloquear o aprobar automáticamente transacciones, denegar servicios financieros, perfilar personas ni tomar decisiones adversas sin validación independiente y supervisión humana.

## Datos y limitaciones

El entrenamiento usa transacciones sintéticas Sparkov: 169.912 transacciones y 200 (debido al costo computacional de ejecutarlo con mas registros) registros de clientes, consolidados desde 60 CSV de transacciones y `customers.csv`. El notebook reporta cero valores faltantes y cero filas duplicadas en esas tablas. La semilla es 42; la partición estratificada por transacción es 70/30 (118.938 entrenamiento y 50.974 prueba) y la selección usa validación cruzada estratificada de cinco particiones.

Se excluyen identificadores como `ssn`, `cc_num`, `acct_num` y `trans_num` de las variables del modelo. La división no agrupa por cliente o tarjeta, por lo que operaciones de una misma entidad pueden aparecer en entrenamiento y prueba. Las métricas pueden sobreestimar la generalización a clientes nuevos; se requiere una evaluación adicional con particiones agrupadas antes de usar el modelo en ese contexto.

Los datos son sintéticos y no representan necesariamente fraude real, otras instituciones, poblaciones o periodos. No se ha documentado una auditoría de equidad por grupos, una calibración para costos de negocio, una validación con datos reales ni un plan de retención. Aunque se retiran identificadores de las features, los datos fuente pueden contener valores sintéticos con apariencia de datos personales; no deben tratarse como autorización para divulgar información.

## Métricas registradas

La selección se basó en el mayor F1 de validación cruzada entre los runs candidatos. Las métricas del run seleccionado son:

| Métrica | Validación cruzada | Prueba reservada |
|---|---:|---:|
| Accuracy | 0.9981 | 0.9984 |
| Precision | 0.9209 | 0.9437 |
| Recall | 0.8995 | 0.9050 |
| F1 | 0.9097 | 0.9240 |
| ROC AUC | 0.9987 | 0.9969 |
| PR AUC | 0.9646 | 0.9693 |

Estas métricas provienen del manifiesto del release. No garantizan el mismo rendimiento ante cambios en la distribución de datos o en las condiciones de uso.

## Contrato de entrada y salida

La API requiere las 17 features numéricas ya derivadas y codificadas, en el orden definido por [inference_schema.json](./exports/inference_schema.json). No transforma una transacción cruda: el consumidor debe reproducir el cálculo temporal, edad, distancia Haversine, indicador IQR y codificaciones categóricas del entrenamiento. Pydantic rechaza campos adicionales y valores fuera de rango o no finitos.

La salida contiene `fraude_predicho` (0 o 1), `probabilidad_fraude` (0 a 1) y `model_version`. La probabilidad no debe interpretarse como una decisión de negocio calibrada; no se documenta un umbral de operación aprobado.

## Dependencias y entorno

El modelo se registró con Python 3.12.9. Las dependencias fijadas para serving están en [requirements-serving.lock](./requirements-serving.lock); las dependencias y sus hashes forman parte del [manifiesto del release](./release/DS-Fraud-Detection-Deber_2/v1/manifest.json). La API valida el SHA-256 del modelo al iniciar y comprueba que las features coincidan con el contrato.

## Riesgos, condiciones y revisión

- **Errores de decisión:** el recall de prueba es 0.9050; algunos fraudes no son detectados. La precisión de 0.9437 también implica falsos positivos. Una persona debe revisar cualquier señal antes de actuar.
- **Sesgo y privacidad:** no hay evaluación de equidad por subgrupos ni autorización para usar datos personales reales. Revisar privacidad, permisos y requisitos institucionales antes de cualquier nuevo uso.
- **Deriva:** volver a evaluar el modelo ante cambios de población, codificaciones, comercios, comportamiento o periodo; monitorizar calidad de entrada y rendimiento si se integra en un entorno controlado.
- **Criterios previos a promoción:** validar con datos representativos independientes, partición por cliente, análisis de falsos positivos/negativos por grupo, calibración y umbral aprobado por responsables del dominio.
- **Rollback:** la versión 1 está en alias `candidate`; no se registra una versión de producción aprobada. No promover el alias a producción hasta completar los criterios anteriores. Si posteriormente se aprueba una versión, documentar la versión estable previa y restaurar el alias a ella ante una regresión.

**Estado:** candidato académico, no aprobado para uso productivo.
