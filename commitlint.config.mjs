export default {
  extends: ['@commitlint/config-conventional'],
  rules: {
    // Mensajes en español: "fix: Corrige el desfase…" no debe fallar por mayúscula inicial.
    'type-enum': [
      2,
      'always',
      [
        'feat',     // Nueva funcionalidad (MINOR)
        'fix',      // Corrección de bug (PATCH)
        'docs',     // Documentación
        'style',    // Formateo / estilo
        'refactor', // Refactorización sin cambio funcional
        'perf',     // Mejora de rendimiento
        'test',     // Pruebas
        'build',    // Sistema de empaquetado o dependencias
        'ci',       // Pipelines y CI/CD
        'chore',    // Mantenimiento general
        'revert',   // Revertir commit previo
      ],
    ],
    // Scopes permitidos: corresponden a los nombres de directorios de los módulos
    // o 'root' / 'all' para cambios transversales en el parent pom o workflows
    'scope-enum': [
      1, // Nivel warning (o 2 para obligatoriedad estricta)
      'always',
      [
        'root',
        'api-firma',
        'docdigital3-ms-firma',
        'lib-cliente-claveunica',
        'lib-seguridad',
        'deps',
        'ci'
      ],
    ],
    'subject-case': [2, 'always', 'lower-case'],
    'subject-empty': [2, 'never'],
    'type-empty': [2, 'never'],
    'subject-max-length': [2, 'always', 100],
  },
};
