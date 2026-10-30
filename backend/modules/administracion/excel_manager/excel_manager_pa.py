import pandas as pd
import uuid

from backend.modules.administracion.excel_manager.base_excel_manager import ExcelManager
from backend.modules.administracion.utils.s3_actions import put_s3_object, get_s3_url


class ExcelManagerPA(ExcelManager):
    def _validate_df(self, **kwargs) -> tuple:
        self.df.fillna("", inplace=True)
        set_df_columns = set(self.df.columns)
        set_questions = set(kwargs["question_types"].keys())
        set_questions.add("Tipo de registro")
        wrong_columns = [f'No debe pasar la columna "{column}".' for column in (set_df_columns - set_questions)]
        missing_columns = [f'Falta pasar la columna "{column}".' for column in (set_questions - set_df_columns)]
        errors = wrong_columns + missing_columns
        if not errors:
            column_values_errors = self._empty_columns_validator(kwargs["procedures_names"])
            wrong_alternatives = []
            for question, alternatives in kwargs["question_types"].items():
                if alternatives != [None]:
                    alternatives.append("")
                    wrong_alternative = self.df.loc[~(self.df[question].astype(str).isin(alternatives)), question]
                    if not wrong_alternative.empty:
                        wrong_alternatives.append(
                            f'La columna "{question}" tiene valores incorrectos en las filas: "{", ".join([str(ind + 2) for ind in wrong_alternative.index])}". Valores correctos: {", ".join(alternatives)}.'
                        )
            errors = column_values_errors + wrong_alternatives
        if errors:
            return self._errors_to_excel(errors), 400
        return {}, 200

    def _empty_columns_validator(self, procedures_names: list) -> list:
        column_values_errors = []
        empty_procedure_name = self.df["Nombre"] == ""
        if empty_procedure_name.any():
            column_values_errors.append('La columna "Nombre" no puede tener valores vacíos.')
        repeated_names = self.df["Nombre"].isin(procedures_names)
        if repeated_names.any():
            column_values_errors.append(
                f'La columna "Nombre" tiene valores ya repetidos en las filas: "{", ".join([str(ind + 2) for ind in repeated_names.index])}".'
            )  # Nombres no disponibles para la institución: {", ".join(procedures_names])}.')
        empty_procedure_name = self.df["Tipo de registro"] == ""
        if empty_procedure_name.any():
            column_values_errors.append('La columna "Tipo de registro" no puede tener valores vacíos.')
        return column_values_errors

    def _errors_to_excel(self, data) -> dict:
        file_name = str(uuid.uuid4()) + ".csv"
        csv_data = pd.Series(data)
        data = csv_data.to_csv(index=False, header=False)
        put_s3_object(
            csv_data=data, bucket_name=self.bucket_name, prefix="errores/caracterizacion/", file_name=file_name
        )
        url = get_s3_url(
            action="get_object", bucket_name=self.bucket_name, prefix="errores/caracterizacion/", file_name=file_name
        )
        return {"url": [url]}
