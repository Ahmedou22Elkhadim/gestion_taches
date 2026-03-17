import oracledb
import sys

# Force Django à utiliser oracledb comme cx_Oracle
sys.modules["cx_Oracle"] = oracledb