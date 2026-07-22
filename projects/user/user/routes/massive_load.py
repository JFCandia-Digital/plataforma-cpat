from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config import cache
from config.db import db
from models import UserModel, RoleModel, OAEModel, UsersOaesRoles, UsersOaesRoles
import json
import os
import pandas as pd
import requests

import logging

logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.INFO)

USER_ROLE_NAME = "ctd"


blp = Blueprint("MassiveLoad", __name__, description="Massive load of users")


def rut_convertion(rut: str)-> str:
    rut = rut.replace(".", "").replace(" ", "").replace(",", "")
    try:
        rut, dv = rut.split("-")
    except ValueError:
        rut = rut[:-1]
        dv = rut[-1]
    return f"{rut}-{dv}"

def str_to_dict(string_value: str) -> dict:
    return json.loads(string_value)


@blp.route("/massive-load")
class MassiveLoadCollection(MethodView):
    @check_permission(ResourceEnum.MASSIVE_LOAD, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    def post(self):
        try:
            # rol de usario debe ser CTD
            file = request.files["Files"]
            df = pd.read_excel(file)
            df = df.replace(r'\r+|\n+|\t+','', regex=True)
            # rut
            df["Rut"] = df["Rut"].apply(rut_convertion)
            df[["rut_numero", "rut_dv"]] = df["Rut"].str.split("-", expand=True)
            df.drop("Rut", axis=1, inplace=True)
            df["rut_numero"] = df["rut_numero"].astype("int32")
            # nombre y apellidos
            df["Primer Nombre"] = df["Primer Nombre"].replace(" ", "").str.capitalize()
            df["Segundo Nombre"] = df["Segundo Nombre"].replace(" ", "").str.capitalize()
            df["Apellido Paterno"] = df[
                "Apellido Paterno"].replace(" ", "").str.capitalize()
            df["Apellido Materno"] = df[
                "Apellido Materno"].replace(" ", "").str.capitalize()
            df["nombres"] = (df["Primer Nombre"]).where(
                df["Segundo Nombre"].isnull(),
                df["Primer Nombre"]+" "+df["Segundo Nombre"])
            df.drop("Primer Nombre", axis=1, inplace=True)
            df.drop("Segundo Nombre", axis=1, inplace=True)
            df["apellido_paterno"] = df.pop("Apellido Paterno")
            df["apellido_materno"] = df.pop("Apellido Materno")
            # email
            df["email"] = df.pop("Correo electrónico")
            df[["email", "second_email"]] = df["email"].str.split(",", expand=True)
            df.pop("second_email")
            df["email"] = df["email"].replace(" ", "")
            df["email"] = df["email"].str.lower()
            # institucion (OAE)
            df["codigo"] = df.pop("EclectoCódigo")
            df["institucion"] = df.pop("Institución")
            df["grupo_institucion"] = df.pop("Grupo Institución según LTD")
        except Exception:
            abort(400, message="An error occurred with content of file.")


        # Create/Update
        role_instance = db.session.query(RoleModel).filter_by(name=USER_ROLE_NAME).first()
        cached_oae_data = cache.get("dataCodificador")
        if cached_oae_data is None:
            r = requests.get(os.getenv('CODIFICADOR_URL'))
            cached_oae_data = r.json()
            cache.set('dataCodificador', cached_oae_data, 86400)
        oaes_dict = {oae["codigo"]: oae for oae in cached_oae_data['codigos']}
        try:
            user_created_count = 0
            user_updated_count = 0
            for _index, row in df.iterrows():
                oae_instance = db.session.query(
                    OAEModel).filter_by(codigo=row["codigo"]).first()
                if not oae_instance:
                    cached_oae = oaes_dict.get(row["codigo"])
                    if cached_oae:
                        oae_instance = OAEModel(
                            codigo=row["codigo"],
                            grupo_institucion=row["grupo_institucion"],
                            descripcion=row["institucion"],
                            codigo_oae=cached_oae["secuencia"],
                            fecha_cambio=cached_oae["fecha_cambio"],
                            fecha_fin=cached_oae["fecha_fin"],
                            fecha_inicio=cached_oae["fecha_inicio"],
                            id_codificacion=cached_oae["IdCodificacion"],
                            info_extra=str_to_dict(cached_oae["info_extra"]),
                            padre=cached_oae["padre"],
                            id_codigo_padre_jerarquico=cached_oae[
                                "id_codigo_padre_jerarquico"],
                            secuencia=cached_oae["secuencia"],
                            identificador=cached_oae["identificador"],
                            vigente=cached_oae["vigente"]
                        )
                    else:
                        oae_instance = OAEModel(
                            codigo=row["codigo"],
                            grupo_institucion=row["grupo_institucion"],
                            descripcion=row["institucion"]
                        )
                    db.session.add(oae_instance)
                    db.session.flush()
                user_instance = db.session.query(
                    UserModel).filter_by(rut_numero=row["rut_numero"]).first()
                if not user_instance:
                    user_instance = UserModel(
                        rut_numero=row['rut_numero'],
                        rut_dv=row['rut_dv'],
                        email=row['email'],
                        nombres=row['nombres'],
                        apellido_paterno=row['apellido_paterno'],
                        apellido_materno=row['apellido_materno']
                    )
                    user_instance.oae = [oae_instance]
                    user_created_count += 1
                else:
                    roles_to_unbound = UsersOaesRoles.query.filter(
                    UsersOaesRoles.user_id==user_instance.id).all()
                    for role_user in roles_to_unbound:
                        role_user.delete()
                    oae_to_unbound = UsersOaesRoles.query.filter(
                    UsersOaesRoles.user_id==user_instance.id).all()
                    oae_id_list = []
                    for oae_user in oae_to_unbound:
                        oae_id_list.append(oae_user.oae_id)
                        oae_user.delete()
                    if oae_instance.id not in oae_id_list:
                        oae_id_list.append(oae_instance.id)
                    user_instance.oae.extend(
                        OAEModel.query.filter(OAEModel.id.in_(oae_id_list)).all())
                    user_updated_count += 1
                user_instance.roles = [role_instance]
                logging.info(f"Usuario {user_instance.nombres} {user_instance.apellido_paterno} {user_instance.apellido_materno} añadido")
                db.session.add(user_instance)
            db.session.commit()
        except TypeError as e:
            abort(500, message="Type error ocurred")
        except SQLAlchemyError:
            abort(500, message="An error occurred while doing massive load.")

        return {
            "message": "Massive load completed.",
            "user_created_count": user_created_count,
            "user_updated_count": user_updated_count
        }, 200
