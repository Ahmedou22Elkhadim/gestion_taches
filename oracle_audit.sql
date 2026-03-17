-- =====================================================
-- AUDIT ET TRAÇABILITÉ ORACLE
-- =====================================================

-- Activation de l'audit Oracle
AUDIT INSERT, UPDATE, DELETE ON TASK BY ACCESS;
AUDIT INSERT, UPDATE, DELETE ON UTILISATEUR BY ACCESS;
AUDIT INSERT, UPDATE, DELETE ON NOTIFICATION BY ACCESS;

-- Vue des activités récentes
CREATE OR REPLACE VIEW V_ACTIVITES_RECENTES AS
SELECT 
    a.DATE_AUDIT,
    u.NOM UTILISATEUR,
    a.ACTION,
    t.TITRE TACHE,
    a.ANCIENNES_VALEURS,
    a.NOUVELLES_VALEURS
FROM AUDIT_TASK a
JOIN UTILISATEUR u ON a.ID_UTILISATEUR = u.ID_UTILISATEUR
JOIN TASK t ON a.ID_TASK = t.ID_TASK
WHERE a.DATE_AUDIT >= SYSDATE - 7
ORDER BY a.DATE_AUDIT DESC;

-- Procédure de rapport d'audit
CREATE OR REPLACE PROCEDURE P_RAPPORT_AUDIT(
    p_date_debut DATE,
    p_date_fin DATE,
    p_id_utilisateur NUMBER DEFAULT NULL
)
IS
    v_cursor SYS_REFCURSOR;
BEGIN
    OPEN v_cursor FOR
    SELECT 
        TO_CHAR(a.DATE_AUDIT, 'DD/MM/YYYY HH24:MI:SS') DATE_AUDIT,
        u.NOM UTILISATEUR,
        u.EMAIL,
        a.ACTION,
        COUNT(*) NOMBRE_ACTIONS
    FROM AUDIT_TASK a
    JOIN UTILISATEUR u ON a.ID_UTILISATEUR = u.ID_UTILISATEUR
    WHERE a.DATE_AUDIT BETWEEN p_date_debut AND p_date_fin
    AND (p_id_utilisateur IS NULL OR a.ID_UTILISATEUR = p_id_utilisateur)
    GROUP BY a.DATE_AUDIT, u.NOM, u.EMAIL, a.ACTION
    ORDER BY a.DATE_AUDIT DESC;
    
    -- Retourner le curseur pour l'application
    DBMS_SQL.RETURN_RESULT(v_cursor);
END P_RAPPORT_AUDIT;
/