export default {
  extends: ['@commitlint/config-conventional'],
  rules: {
    // Mensajes en español: "fix: Corrige el desfase…" no debe fallar por mayúscula inicial.
    'subject-case': [0],
  },
};
