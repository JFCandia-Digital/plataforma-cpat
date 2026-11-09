export const getLabel = ({ etiqueta_pregunta, pregunta }) => {
  return etiqueta_pregunta?.includes(".")
    ? pregunta
    : etiqueta_pregunta + ". " + pregunta;
};
