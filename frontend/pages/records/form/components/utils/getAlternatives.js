export const getAlternatives = (alternatives, { id_pregunta, indice }) => {

  //Banderilla agregada temporalmente para la ejecución de la pregunta 35
      if (id_pregunta === parseInt(64 + `${indice}`)) {
          return alternatives.filter((obj) => obj.id_pregunta == 64 && obj.show == true)
      }
      const filteredAlternatives = alternatives.filter((obj) => obj.id_pregunta == id_pregunta && obj.show == true)
      return removeAlternativesDuplicates(filteredAlternatives)
  }
    
  const removeAlternativesDuplicates = (alternatives) => {
      const filteredAlternatives = new Set();
    
      const filtered = alternatives.filter((alternative) => {
        const item = JSON.stringify(alternative);
        if (!filteredAlternatives.has(item)) {
          filteredAlternatives.add(item);
          return true;
        }
        return false;
      });
    
      return filtered;
    };
    
