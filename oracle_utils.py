import oracledb
from django.conf import settings
import logging
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)

class OracleUtils:
    """Utilitaires pour les opérations Oracle avancées"""
    
    @staticmethod
    def execute_query(query, params=None):
        """Exécute une requête SQL et retourne les résultats"""
        connection = None
        cursor = None
        try:
            connection = oracledb.connect(
                user=settings.DATABASES['default']['USER'],
                password=settings.DATABASES['default']['PASSWORD'],
                dsn=settings.DATABASES['default']['NAME']
            )
            cursor = connection.cursor()
            cursor.execute(query, params or [])
            
            # Si c'est un SELECT
            if query.strip().upper().startswith('SELECT'):
                columns = [col[0] for col in cursor.description]
                results = [dict(zip(columns, row)) for row in cursor.fetchall()]
                return results
            else:
                connection.commit()
                return cursor.rowcount
                
        except oracledb.Error as error:
            logger.error(f"Erreur Oracle: {error}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @staticmethod
    def call_procedure(procedure_name, params=None):
        """Appelle une procédure stockée Oracle"""
        connection = None
        cursor = None
        try:
            connection = oracledb.connect(
                user=settings.DATABASES['default']['USER'],
                password=settings.DATABASES['default']['PASSWORD'],
                dsn=settings.DATABASES['default']['NAME']
            )
            cursor = connection.cursor()
            cursor.callproc(procedure_name, params or [])
            connection.commit()
            
        except oracledb.Error as error:
            logger.error(f"Erreur procédure {procedure_name}: {error}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @staticmethod
    def call_function(function_name, return_type, params=None):
        """Appelle une fonction stockée Oracle"""
        connection = None
        cursor = None
        try:
            connection = oracledb.connect(
                user=settings.DATABASES['default']['USER'],
                password=settings.DATABASES['default']['PASSWORD'],
                dsn=settings.DATABASES['default']['NAME']
            )
            cursor = connection.cursor()
            result = cursor.callfunc(function_name, return_type, params or [])
            return result
            
        except oracledb.Error as error:
            logger.error(f"Erreur fonction {function_name}: {error}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @staticmethod
    def get_execution_plan(sql_query):
        """Obtient le plan d'exécution d'une requête"""
        connection = None
        cursor = None
        try:
            connection = oracledb.connect(
                user=settings.DATABASES['default']['USER'],
                password=settings.DATABASES['default']['PASSWORD'],
                dsn=settings.DATABASES['default']['NAME']
            )
            cursor = connection.cursor()
            
            # EXPLAIN PLAN
            cursor.execute(f"EXPLAIN PLAN FOR {sql_query}")
            
            # Récupérer le plan
            cursor.execute("""
                SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)
            """)
            
            results = cursor.fetchall()
            return '\n'.join([row[0] for row in results])
            
        except oracledb.Error as error:
            logger.error(f"Erreur plan d'exécution: {error}")
            return f"Erreur: {error}"
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @staticmethod
    def export_to_dataframe(query, params=None):
        """Exporte les résultats d'une requête vers pandas DataFrame"""
        connection = None
        try:
            connection = oracledb.connect(
                user=settings.DATABASES['default']['USER'],
                password=settings.DATABASES['default']['PASSWORD'],
                dsn=settings.DATABASES['default']['NAME']
            )
            df = pd.read_sql(query, connection, params=params)
            return df
        except Exception as error:
            logger.error(f"Erreur export DataFrame: {error}")
            raise
        finally:
            if connection:
                connection.close()