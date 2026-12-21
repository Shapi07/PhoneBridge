import json
import sqlite3
from contextlib import closing


class Store:
    def __init__(self, path):
        self.path = path
        self.query(
            "create table if not exists history(date,name,size,type,direction,device,seconds,status,path,sha256)"
        )
        self.query("create table if not exists prefs(id primary key,value)")

    def query(self, sql, *args):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute(sql, args).fetchall()

    def settings(self):
        return json.loads(dict(self.query("select * from prefs")).get(1, "{}"))

    def save(self, obj):
        self.query("replace into prefs values(1,?)", json.dumps(obj))
