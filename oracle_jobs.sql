-- =====================================================
-- JOBS PLANIFIÉS ORACLE
-- =====================================================

BEGIN
    -- Suppression des jobs existants
    FOR job_rec IN (SELECT job_name FROM dba_scheduler_jobs WHERE job_name LIKE 'JOB_%')
    LOOP
        DBMS_SCHEDULER.DROP_JOB(job_rec.job_name);
    END LOOP;
END;
/

-- Job quotidien pour vérifier les échéances
BEGIN
    DBMS_SCHEDULER.CREATE_JOB (
        job_name        => 'JOB_VERIFICATION_ECHEANCES',
        job_type        => 'PLSQL_BLOCK',
        job_action      => 'BEGIN
                            FOR task_rec IN (
                                SELECT ID_TASK, ID_UTILISATEUR, TITRE, DATE_LIMITE 
                                FROM TASK 
                                WHERE STATUT NOT IN (''TERMINEE'', ''ANNULEE'')
                                AND DATE_LIMITE BETWEEN SYSDATE AND SYSDATE + 2
                                AND ID_TASK NOT IN (
                                    SELECT DISTINCT ID_TASK 
                                    FROM NOTIFICATION 
                                    WHERE TYPE_NOTIFICATION = ''RAPPEL_ECHEANCE''
                                    AND DATE_NOTIFICATION >= TRUNC(SYSDATE)
                                )
                            ) LOOP
                                INSERT INTO NOTIFICATION (
                                    ID_TASK, ID_UTILISATEUR, MESSAGE, 
                                    TYPE_NOTIFICATION, DATE_ENVOI
                                ) VALUES (
                                    task_rec.ID_TASK,
                                    task_rec.ID_UTILISATEUR,
                                    ''Rappel: La tâche "'' || task_rec.TITRE || 
                                    ''" est à échéance le '' || 
                                    TO_CHAR(task_rec.DATE_LIMITE, ''DD/MM/YYYY'') || 
                                    '' (dans '' || ROUND(task_rec.DATE_LIMITE - SYSDATE) || '' jour(s))'',
                                    ''RAPPEL_ECHEANCE'',
                                    SYSDATE
                                );
                            END LOOP;
                            
                            -- Vérification des tâches en retard
                            FOR task_rec IN (
                                SELECT ID_TASK, ID_UTILISATEUR, TITRE, DATE_LIMITE 
                                FROM TASK 
                                WHERE STATUT NOT IN (''TERMINEE'', ''ANNULEE'')
                                AND DATE_LIMITE < SYSDATE
                                AND ID_TASK NOT IN (
                                    SELECT DISTINCT ID_TASK 
                                    FROM NOTIFICATION 
                                    WHERE TYPE_NOTIFICATION = ''ALERTE_RETARD''
                                    AND DATE_NOTIFICATION >= TRUNC(SYSDATE - 1)
                                )
                            ) LOOP
                                INSERT INTO NOTIFICATION (
                                    ID_TASK, ID_UTILISATEUR, MESSAGE, 
                                    TYPE_NOTIFICATION, DATE_ENVOI
                                ) VALUES (
                                    task_rec.ID_TASK,
                                    task_rec.ID_UTILISATEUR,
                                    ''URGENT: La tâche "'' || task_rec.TITRE || 
                                    ''" est en retard depuis le '' || 
                                    TO_CHAR(task_rec.DATE_LIMITE, ''DD/MM/YYYY''),
                                    ''ALERTE_RETARD'',
                                    SYSDATE
                                );
                            END LOOP;
                            COMMIT;
                           END;',
        start_date      => SYSTIMESTAMP,
        repeat_interval => 'FREQ=HOURLY;INTERVAL=6',
        enabled         => TRUE,
        comments        => 'Vérification des échéances de tâches'
    );
END;
/

-- Job quotidien pour nettoyer les anciennes notifications
BEGIN
    DBMS_SCHEDULER.CREATE_JOB (
        job_name        => 'JOB_NETTOYAGE_NOTIFICATIONS',
        job_type        => 'PLSQL_BLOCK',
        job_action      => 'BEGIN
                            DELETE FROM NOTIFICATION 
                            WHERE VUE = ''O'' 
                            AND DATE_NOTIFICATION < SYSDATE - 30;
                            COMMIT;
                           END;',
        start_date      => SYSTIMESTAMP,
        repeat_interval => 'FREQ=DAILY;BYHOUR=3',
        enabled         => TRUE,
        comments        => 'Nettoyage des anciennes notifications'
    );
END;
/

-- Job pour actualiser les statistiques
BEGIN
    DBMS_SCHEDULER.CREATE_JOB (
        job_name        => 'JOB_ACTUALISATION_STATS',
        job_type        => 'PLSQL_BLOCK',
        job_action      => 'BEGIN
                            INSERT INTO STATISTIQUES_TACHE (
                                DATE_STAT, TOTAL_TACHES, TACHES_TERMINEES,
                                TACHES_EN_COURS, TACHES_EN_ATTENTE, TACHES_ANNULEES,
                                PRIORITE_HAUTE, PRIORITE_MOYENNE, PRIORITE_BASSE,
                                TEMPS_MOYEN_REALISATION
                            )
                            SELECT 
                                TRUNC(SYSDATE),
                                COUNT(*),
                                SUM(CASE WHEN STATUT = ''TERMINEE'' THEN 1 ELSE 0 END),
                                SUM(CASE WHEN STATUT = ''EN_COURS'' THEN 1 ELSE 0 END),
                                SUM(CASE WHEN STATUT = ''EN_ATTENTE'' THEN 1 ELSE 0 END),
                                SUM(CASE WHEN STATUT = ''ANNULEE'' THEN 1 ELSE 0 END),
                                SUM(CASE WHEN PRIORITE IN (''HAUTE'', ''CRITIQUE'') THEN 1 ELSE 0 END),
                                SUM(CASE WHEN PRIORITE = ''MOYENNE'' THEN 1 ELSE 0 END),
                                SUM(CASE WHEN PRIORITE = ''BASSE'' THEN 1 ELSE 0 END),
                                ROUND(AVG(CASE WHEN DATE_TERMINEE IS NOT NULL 
                                          THEN DATE_TERMINEE - DATE_CREATION END), 1)
                            FROM TASK
                            WHERE DATE_CREATION >= TRUNC(SYSDATE - 1);
                            
                            -- Rafraîchir la vue matérialisée
                            DBMS_MVIEW.REFRESH(''MV_STATISTIQUES_JOURNALIERES'');
                            COMMIT;
                           END;',
        start_date      => SYSTIMESTAMP,
        repeat_interval => 'FREQ=DAILY;BYHOUR=1',
        enabled         => TRUE,
        comments        => 'Actualisation des statistiques'
    );
END;
/

-- Vérification des jobs
SELECT job_name, status, last_start_date, next_run_date
FROM dba_scheduler_jobs
WHERE job_name LIKE 'JOB_%';