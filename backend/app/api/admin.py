import sqlite3
from fastapi import APIRouter, Depends
from app.core.config import get_settings
from app.core.observability import metrics
from app.core.security import UserContext, require_admin
router=APIRouter(prefix='/api/v1/admin',tags=['admin'])
@router.get('/metrics')
def get_metrics(_: UserContext=Depends(require_admin)) -> dict:
    with sqlite3.connect(get_settings().database_path) as con: count=con.execute('SELECT COUNT(*) FROM documents').fetchone()[0]
    return {'document_count':count, **metrics.snapshot(), 'retrieval_failures':0}
