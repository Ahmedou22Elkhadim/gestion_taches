from django.db import models
from django.contrib.auth.hashers import make_password, check_password
import oracledb
from django.conf import settings
import logging
from datetime import datetime
logger = logging.getLogger(__name__)

class OracleConnection:
    """Gestionnaire de connexion Oracle"""
    
    @staticmethod
    def get_connection():
        try:
            connection = oracledb.connect(
                user=settings.DATABASES['default']['USER'],
                password=settings.DATABASES['default']['PASSWORD'],
                dsn=settings.DATABASES['default']['NAME']
            )
            return connection
        except oracledb.Error as error:
            logger.error(f"Erreur de connexion Oracle: {error}")
            raise

class UtilisateurManager:
    """Gestion des utilisateurs via Oracle"""
    
    @staticmethod
    def authenticate(email, password):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT ID_UTILISATEUR, NOM, EMAIL, MOT_DE_PASSE, ROLE 
                FROM UTILISATEUR 
                WHERE EMAIL = :1 AND ACTIF = 'O'
            """, [email])
            
            user = cursor.fetchone()
            if user and check_password(password, user[3]):
                return {
                    'id': user[0],
                    'nom': user[1],
                    'email': user[2],
                    'role': user[4]
                }
            return None
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def create_user(nom, email, password, role='UTILISATEUR'):
        connection = OracleConnection.get_connection()
        try:
          cursor = connection.cursor()
          hashed_password = make_password(password)

          id_var = cursor.var(oracledb.NUMBER)

          cursor.execute("""
            INSERT INTO UTILISATEUR (NOM, EMAIL, MOT_DE_PASSE, ROLE, DATE_CREATION)
            VALUES (:1, :2, :3, :4, SYSDATE)
            RETURNING ID_UTILISATEUR INTO :5
          """, [nom, email, hashed_password, role, id_var])

          user_id = id_var.getvalue()[0]

          connection.commit()
          return user_id

        except oracledb.IntegrityError:
          connection.rollback()
          raise Exception("Email déjà utilisé")

        finally:
          cursor.close()
          connection.close()

    
    @staticmethod
    def get_user_by_id(user_id):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT ID_UTILISATEUR, NOM, EMAIL, ROLE 
                FROM UTILISATEUR 
                WHERE ID_UTILISATEUR = :1 AND ACTIF = 'O'
            """, [user_id])
            
            user = cursor.fetchone()
            if user:
                return {
                    'id': user[0],
                    'nom': user[1],
                    'email': user[2],
                    'role': user[3]
                }
            return None
        finally:
            cursor.close()
            connection.close()

class TaskManager:
    """Gestion des tâches via procédures Oracle"""
    
    @staticmethod  # <-- Bien indenté (4 espaces)
    def create_task(user_id, titre, description, date_limite, priorite='MOYENNE', categorie='GENERAL'):
        # corps de la fonction indenté (8 espaces)
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            task_id_var = cursor.var(oracledb.NUMBER)
            
            cursor.callproc(
                'P_CREER_TACHE',
                [user_id, titre, description, date_limite, priorite, categorie, task_id_var]
            )
            
            connection.commit()
            task_id = task_id_var.getvalue()
            
            if isinstance(task_id, (list, tuple)):
                task_id = task_id[0]
            
            if task_id is not None:
                task_id = int(float(task_id))
                
            return task_id
            
        except oracledb.Error as e:
            if connection:
                connection.rollback()
            raise Exception(str(e).split('\n')[0])
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @staticmethod  # <-- Bien indenté
    def get_user_tasks(user_id, statut=None, priorite=None, categorie=None):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            
            # Requête simplifiée
            cursor.execute("""
                SELECT 
                    ID_TASK,
                    TITRE,
                    DESCRIPTION,
                    TO_CHAR(DATE_CREATION, 'DD/MM/YYYY') as DATE_CREATION,
                    TO_CHAR(DATE_LIMITE, 'DD/MM/YYYY') as DATE_LIMITE,
                    PRIORITE,
                    STATUT,
                    CATEGORIE
                FROM TASK 
                WHERE ID_UTILISATEUR = :1
                ORDER BY DATE_LIMITE ASC
            """, [user_id])
            
            columns = [col[0] for col in cursor.description]
            tasks = []
            
            for row in cursor.fetchall():
                task = dict(zip(columns, row))
                
                # Ajouter les champs calculés
                if task['STATUT'] == 'TERMINEE':
                    task['ETAT'] = 'Terminée'
                    task['BADGE_COULEUR'] = 'success'
                else:
                    task['ETAT'] = 'En cours'
                    task['BADGE_COULEUR'] = 'warning'
                
                tasks.append(task)
            
            return tasks
            
        except Exception as e:
            print(f"Erreur: {e}")
            return []
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def update_task(task_id, user_id, **kwargs):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            
            params = {
                'p_id_task': task_id,
                'p_id_utilisateur': user_id,
                'p_titre': kwargs.get('titre'),
                'p_description': kwargs.get('description'),
                'p_date_limite': kwargs.get('date_limite'),
                'p_priorite': kwargs.get('priorite'),
                'p_categorie': kwargs.get('categorie'),
                'p_statut': kwargs.get('statut')
            }
            
            cursor.callproc('P_MODIFIER_TACHE', list(params.values()))
            connection.commit()
            
        except oracledb.Error as e:
            if connection:
                connection.rollback()
            raise Exception(str(e))
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @staticmethod
    def delete_task(task_id, user_id):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            cursor.callproc('P_SUPPRIMER_TACHE', [task_id, user_id])
            connection.commit()
        except oracledb.Error as e:
            if connection:
                connection.rollback()
            raise Exception(str(e))
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @staticmethod
    def complete_task(task_id, user_id):
        connection = None
        cursor = None
        
        try:
            connection = OracleConnection.get_connection()
            cursor = connection.cursor()
            
            cursor.callproc('P_TERMINER_TACHE', [task_id, user_id])
            connection.commit()
            return True
            
        except oracledb.Error as e:
            if connection:
                connection.rollback()
            
            error_msg = str(e)
            if "ORA-02290" in error_msg:
                raise Exception("Impossible de terminer une tâche avec une date limite antérieure à la date de création")
            else:
                raise Exception(f"Erreur base de données: {error_msg}")
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @staticmethod
    def get_task_detail(task_id, user_id):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            
            cursor.execute("""
                SELECT 
                    t.ID_TASK,
                    t.TITRE,
                    t.DESCRIPTION,
                    TO_CHAR(t.DATE_CREATION, 'DD/MM/YYYY HH24:MI') as DATE_CREATION,
                    TO_CHAR(t.DATE_LIMITE, 'DD/MM/YYYY') as DATE_LIMITE,
                    TO_CHAR(t.DATE_TERMINEE, 'DD/MM/YYYY HH24:MI') as DATE_TERMINEE,
                    t.PRIORITE,
                    t.STATUT,
                    t.CATEGORIE,
                    CASE 
                        WHEN t.STATUT = 'TERMINEE' THEN 'Terminée'
                        WHEN t.DATE_LIMITE < SYSDATE AND t.STATUT != 'TERMINEE' THEN 'En retard'
                        ELSE 'Dans les délais'
                    END ETAT,
                    ROUND(t.DATE_LIMITE - SYSDATE) JOURS_RESTANTS,
                    u.NOM UTILISATEUR_NOM,
                    u.EMAIL UTILISATEUR_EMAIL
                FROM TASK t
                JOIN UTILISATEUR u ON t.ID_UTILISATEUR = u.ID_UTILISATEUR
                WHERE t.ID_TASK = :1 AND t.ID_UTILISATEUR = :2
            """, [task_id, user_id])
            
            row = cursor.fetchone()
            
            if row:
                columns = [col[0] for col in cursor.description]
                return dict(zip(columns, row))
            return None
            
        except Exception as e:
            print(f"Erreur: {e}")
            return None
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

class NotificationManager:
    """Gestion des notifications"""
    
    @staticmethod
    def get_user_notifications(user_id, non_lues_seulement=True):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            
            # Modifiez la requête pour inclure ID_TASK explicitement
            query = """
                SELECT 
                    n.ID_NOTIFICATION, 
                    n.ID_TASK,  -- Important: inclure ID_TASK
                    n.MESSAGE, 
                    TO_CHAR(n.DATE_NOTIFICATION, 'DD/MM/YYYY HH24:MI') DATE_NOTIFICATION,
                    n.VUE, 
                    n.TYPE_NOTIFICATION,
                    t.TITRE as TITRE_TACHE
                FROM NOTIFICATION n
                JOIN TASK t ON n.ID_TASK = t.ID_TASK
                WHERE n.ID_UTILISATEUR = :1
            """
            
            if non_lues_seulement:
                query += " AND n.VUE = 'N'"
            
            query += " ORDER BY n.DATE_NOTIFICATION DESC"
            
            cursor.execute(query, [user_id])
            
            columns = [col[0] for col in cursor.description]
            notifications = []
            for row in cursor.fetchall():
                notif = dict(zip(columns, row))
                # S'assurer que ID_TASK est présent et est un nombre
                if notif.get('ID_TASK'):
                    notifications.append(notif)
                else:
                    print(f"Attention: Notification {notif.get('ID_NOTIFICATION')} sans ID_TASK")
            
            return notifications
        except Exception as e:
            print(f"Erreur dans get_user_notifications: {e}")
            return []
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def mark_as_read(notification_id, user_id):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("""
                UPDATE NOTIFICATION 
                SET VUE = 'O' 
                WHERE ID_NOTIFICATION = :1 
                AND ID_UTILISATEUR = :2
            """, [notification_id, user_id])
            connection.commit()
        except oracledb.Error as e:
            connection.rollback()
            raise Exception(str(e))
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def get_notification_count(user_id):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM NOTIFICATION 
                WHERE ID_UTILISATEUR = :1 AND VUE = 'N'
            """, [user_id])
            return cursor.fetchone()[0]
        finally:
            cursor.close()
            connection.close()

    @staticmethod
    def get_task_detail(task_id, user_id):
        """Récupère les détails d'une tâche spécifique"""
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            
            # Requête pour récupérer les détails de la tâche
            cursor.execute("""
                SELECT 
                    t.ID_TASK,
                    t.ID_UTILISATEUR,
                    t.TITRE,
                    t.DESCRIPTION,
                    TO_CHAR(t.DATE_CREATION, 'DD/MM/YYYY HH24:MI') as DATE_CREATION,
                    TO_CHAR(t.DATE_LIMITE, 'DD/MM/YYYY') as DATE_LIMITE,
                    TO_CHAR(t.DATE_TERMINEE, 'DD/MM/YYYY HH24:MI') as DATE_TERMINEE,
                    t.PRIORITE,
                    t.STATUT,
                    t.CATEGORIE,
                    t.TEMPS_ESTIME,
                    t.TEMPS_REEL,
                    CASE 
                        WHEN t.STATUT = 'TERMINEE' THEN 'Terminée'
                        WHEN t.DATE_LIMITE < SYSDATE AND t.STATUT != 'TERMINEE' THEN 'En retard'
                        WHEN t.DATE_LIMITE - SYSDATE <= 2 AND t.STATUT != 'TERMINEE' THEN 'Échéance imminente'
                        ELSE 'Dans les délais'
                    END ETAT,
                    ROUND(t.DATE_LIMITE - SYSDATE) JOURS_RESTANTS,
                    u.NOM UTILISATEUR_NOM,
                    u.EMAIL UTILISATEUR_EMAIL
                FROM TASK t
                JOIN UTILISATEUR u ON t.ID_UTILISATEUR = u.ID_UTILISATEUR
                WHERE t.ID_TASK = :1 AND t.ID_UTILISATEUR = :2
            """, [task_id, user_id])
            
            row = cursor.fetchone()
            
            if row:
                columns = [col[0] for col in cursor.description]
                task_detail = dict(zip(columns, row))
                
                # Ajouter des informations supplémentaires
                if task_detail.get('DATE_TERMINEE'):
                    task_detail['EST_TERMINEE'] = True
                else:
                    task_detail['EST_TERMINEE'] = False
                
                return task_detail
            else:
                return None
                
        except Exception as e:
            print(f"Erreur dans get_task_detail: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            cursor.close()
            connection.close()

    

class StatistiquesManager:
    """Gestion des statistiques"""
    
    @staticmethod
    def get_user_stats(user_id):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            
            # CORRECTION: Un seul paramètre
            cursor.execute("""
                SELECT 
                    COUNT(*) TOTAL,
                    SUM(CASE WHEN STATUT = 'TERMINEE' THEN 1 ELSE 0 END) TERMINEES,
                    SUM(CASE WHEN STATUT = 'EN_COURS' THEN 1 ELSE 0 END) EN_COURS,
                    SUM(CASE WHEN STATUT = 'EN_ATTENTE' THEN 1 ELSE 0 END) EN_ATTENTE,
                    SUM(CASE WHEN PRIORITE IN ('HAUTE', 'CRITIQUE') THEN 1 ELSE 0 END) PRIORITE_HAUTE,
                    SUM(CASE WHEN DATE_LIMITE < SYSDATE AND STATUT != 'TERMINEE' THEN 1 ELSE 0 END) EN_RETARD
                FROM TASK 
                WHERE ID_UTILISATEUR = :1
            """, [user_id])  # 👈 1 seul paramètre
            
            row = cursor.fetchone()
            
            if row:
                stats = {
                    'TOTAL': row[0] or 0,
                    'TERMINEES': row[1] or 0,
                    'EN_COURS': row[2] or 0,
                    'EN_ATTENTE': row[3] or 0,
                    'PRIORITE_HAUTE': row[4] or 0,
                    'EN_RETARD': row[5] or 0,
                }
                
                # Calculer le taux de complétion
                if stats['TOTAL'] > 0:
                    stats['TAUX_COMPLETION'] = round((stats['TERMINEES'] / stats['TOTAL']) * 100, 2)
                else:
                    stats['TAUX_COMPLETION'] = 0
                
                return stats
            return None
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def get_global_stats():
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT * FROM MV_STATISTIQUES_JOURNALIERES")
            
            columns = [col[0] for col in cursor.description]
            row = cursor.fetchone()
            
            if row:
                return dict(zip(columns, row))
            return None
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def get_category_distribution(user_id):
        connection = OracleConnection.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT CATEGORIE, COUNT(*) NOMBRE
                FROM TASK
                WHERE ID_UTILISATEUR = :1
                GROUP BY CATEGORIE
                ORDER BY NOMBRE DESC
            """, [user_id])
            
            return [{'categorie': row[0], 'nombre': row[1]} 
                    for row in cursor.fetchall()]
        finally:
            cursor.close()
            connection.close()