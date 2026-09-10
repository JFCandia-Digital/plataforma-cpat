import logging
from typing import List
from cpat_api.modules.reporte.config import db
from cpat_api.modules.reporte.models.base import AuditModel
from cpat_api.modules.reporte.utils.helpers import rejoin_sql_by_clause
from cpat_api.modules.reporte.utils.queries import get_institutions_counter, get_total_pa_counter, total_pa, resume_institution

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class Indicator(AuditModel):
    """
    Class to represent an Indicator in CPAT.
    """
    __tablename__ = 'indicadores'
    __table_args__ = {'schema': 'cpat'}

    # Fields
    id = db.Column('id', db.Integer, primary_key=True, autoincrement=True)
    report_id = db.Column('id_reporte', db.Integer, db.ForeignKey('cpat.reportes.id'))
    name = db.Column('nombre', db.String(255), nullable=False)
    kind = db.Column('tipo', db.String(255), nullable=True)
    is_visible = db.Column('visible', db.Boolean, default=True)
    query = db.Column('query', db.Text, nullable=True)
    query_percent = db.Column('query_percent', db.Text, nullable=True)
    description = db.Column('descripcion', db.String(255), nullable=True)

    def __str__(self):
        return self.name


    def get_pa(self, id: int) -> List[str]:
        if id == 18:
            return ['PA', 'PT']
        elif id == 19:
            return ['TR']
        return ['PA', 'PT', 'TR']


    def get_query_result(self, oae: int) -> dict:

        """
        Execute the indicator query and return the result.

        :param oae: The OAE to filter query.
        :return: String representation of the query result.
        """
        if not self.query:
            return { 'value': '0' }
        value = {'value' : '0', 'percent': 0 }

        if self.id==22:
            return { 'value':  total_pa(oae, ['PA', 'PT'], True ) }

        sql = rejoin_sql_by_clause(self.query, 'where', 'pa.id_institucion = any(%s) and')

        query_data = (oae,)
        # Workaround to handle admin report.
        if self.report_id == 15:
            # logger.info('Reporte admin')
            sql = self.query

        # logger.info(f'Executing query: {sql} with params: {oae}')
        # logger.info(f'query_data: {query_data}')
        with DBConnector().get_conn() as con:
            result = None
            try:
                result = con.execute(sql, query_data).fetchone() or {}
            except Exception:
                logger.exception(sql)
                logger.exception(f'Params {query_data}')
                logger.exception('Error al ejecutar consulta')
                raise
            value['value'] =  result.get('count', '0') if result else '0' 
            value['percent'] = 0
            if self.kind in ('percentage', 'process_code'):
                try:

                    pa = self.get_pa(self.id)

                    value['value'] = total_pa(oae, pa )
               
                    #Calcular el porcentaje
                    if value['value'] == 0:
                        value['percent'] = 0
                    else:
                        result2 = con.execute( self.query_percent, query_data ).fetchone() or {}
                        
                        total = result2.get('percent', '0' )
                        value['percent'] = round(100 * value['value'] / total, 2)
                except Exception:
                    logger.exception(f'Error al ejecutar consulta: << {self.query_percent} >>')

            return value


    def get_query_resume(self) -> dict:
        
        try:
            resume = resume_institution()
            data = {
                "name": "Resumen de instituciones",
                "indicators": resume[0]["indicators"] 
                }
            # logger.info(f"Retornando resumen de instituciones: {data}")
            return data

        except Exception as e:        
            logger.exception(f'error get_query_resume {e}')
            return {
                "name": "Resumen de instituciones",
                "indicators": []
            }
