from backend.modules.administracion.excel_manager.base_excel_manager import ExcelManager


class ExcelManagerUsers(ExcelManager):
    columns_types = {
        "rut": ["int64"],
        "digito_verificador": ["int32", "int64", "object"],
        "nombres": ["object"],
        "apellidos": ["object"],
        "correo": ["object"],
        "perfil": ["object"],
        "codigo_oae": ["object"],
    }

    def _validate_df(self) -> tuple:
        errors = {"errores": {}}
        if len(self.df.columns) > len(self.columns_types):
            self.df = self.df.iloc[:, :-1]

        for column in set(self.df.columns) - set(self.columns_types.keys()):
            errors["errores"].setdefault(column, []).append("No debe pasar la columna.")

        for column in set(self.columns_types.keys()) - set(self.df.columns):
            errors["errores"].setdefault(column, []).append("Falta pasar la columna.")

        if list(self.columns_types.keys()) != list(self.df.columns):
            errors["errores"]["orden_columnas"] = [
                f"El orden de las columnas es incorrecto, debe ser {(', ').join(self.columns_types.keys())}."
            ]

        for column, data_type in self.df.dtypes.items():
            if column in self.columns_types and data_type not in self.columns_types[column]:
                errors["errores"].setdefault(column, []).append(
                    f"La columna {column} tiene un tipo de dato incorrecto, debe ser {self.columns_types[column]}."
                )

        check_rut_len = [
            f"Corregir el rut {rut}, debe tener 8 digitos." for rut in self.df["rut"] if 999999 > rut < 100000000
        ]
        if check_rut_len:
            errors["errores"].setdefault("rut", []).extend(check_rut_len)

        check_digit_len = [
            f"Corregir el digito verificador {digit}, debe tener 1 digito."
            for digit in self.df["digito_verificador"]
            if len(str(digit)) != 1
        ]
        if check_digit_len:
            errors["errores"].setdefault("digito_verificador", []).extend(check_digit_len)

        check_empty_values = list(self.df.columns[self.df.isnull().any()])
        if check_empty_values:
            errors["columnas_vacias"] = [
                f"Las columnas no pueden tener valores vacíos. Columnas con valores vacíos: {', '.join(check_empty_values)}."
            ]

        if not errors["errores"].get("rut"):
            self._check_duplicated_rut(errors)

        if errors["errores"]:
            return errors, 400

        return {}, 200

    def _check_duplicated_rut(self, errors):
        """
        Checks duplicated rut in the dataframe
        """
        duplicated = self.df.duplicated(subset=["rut"])
        if not errors["errores"].get("orden_columnas") and duplicated.any():
            errors["errores"]["usuarios_duplicados"] = list(
                set(row[0] for row in self.df[duplicated].itertuples(index=False))
            )
