"""Small reusable SQLite/FastAPI foundation for this standalone portfolio MVP."""
from contextlib import contextmanager
from pathlib import Path
import datetime as dt
import json
import os
import sqlite3
from typing import Any
from fastapi import FastAPI, HTTPException, Body
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent

def field(key, label, kind="text", **kwargs):
    return dict(key=key, label=label, kind=kind, required=kwargs.pop("required", True), **kwargs)

def entity(label, singular, fields, *, columns=None, editable=True, creatable=True, deletable=False):
    return dict(label=label, singular=singular, fields=fields,
                columns=columns or [f["key"] for f in fields if f["kind"]!="textarea"][:7],
                editable=editable, creatable=creatable, deletable=deletable)

def action(key, label, fields=()):
    return dict(key=key,label=label,fields=list(fields))

def metric(label, entity, *, field=None, matches=None, total=None, format=None):
    return dict(label=label, entity=entity, field=field, matches=matches, total=total, format=format)

def fail(message, status=400):
    raise HTTPException(status_code=status, detail=message)

class Store:
    def __init__(self, connection): self.conn = connection
    def all(self, name):
        rows=self.conn.execute("SELECT id,payload FROM records WHERE entity=? ORDER BY id DESC",(name,))
        return [dict(id=r[0],**json.loads(r[1])) for r in rows]
    def get(self, name, key):
        row=self.conn.execute("SELECT payload FROM records WHERE entity=? AND id=?",(name,key)).fetchone()
        if row is None: fail(f"{name} record not found",404)
        return dict(id=key,**json.loads(row[0]))
    def create(self,name,data):
        v={k:x for k,x in data.items() if k!="id"}
        cur=self.conn.execute("INSERT INTO records(entity,payload) VALUES (?,?)",(name,json.dumps(v)))
        return dict(id=cur.lastrowid,**v)
    def update(self,name,key,changes):
        row=self.get(name,key)
        row.update(changes)
        v={k:x for k,x in row.items() if k!="id"}
        self.conn.execute("UPDATE records SET payload=? WHERE entity=? AND id=?",(json.dumps(v),name,key))
        return dict(id=key,**v)
    def delete(self,name,key):
        self.get(name,key)
        self.conn.execute("DELETE FROM records WHERE entity=? AND id=?",(name,key))

class Database:
    def __init__(self,path,seed):
        self.path=str(path)
        if self.path == ":memory:": raise ValueError("Use a file-backed SQLite database")
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        with self.session() as store:
            store.conn.executescript("CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY AUTOINCREMENT, entity TEXT NOT NULL, payload TEXT NOT NULL); CREATE INDEX IF NOT EXISTS entity_idx ON records(entity); CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY);")
            # initialization is serialized with a write transaction
            store.conn.execute("BEGIN IMMEDIATE")
            if not store.conn.execute("SELECT key FROM meta WHERE key='seeded'").fetchone():
                seed(store)
                store.conn.execute("INSERT INTO meta VALUES('seeded')")
    @contextmanager
    def session(self, write=False):
        conn=sqlite3.connect(self.path, timeout=10)
        conn.execute("PRAGMA busy_timeout=10000")
        try:
            if write: conn.execute("BEGIN IMMEDIATE")
            yield Store(conn)
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally: conn.close()

def validate(fields, raw, store):
    if not isinstance(raw,dict): fail("Expected a JSON object")
    keys={f["key"] for f in fields}
    if set(raw)-keys: fail("Unknown fields: "+", ".join(sorted(set(raw)-keys)))
    values={}
    for f in fields:
        key,label,kind=f["key"],f["label"],f["kind"]
        val=raw.get(key,f.get("default"))
        if val is None or val=="":
            if f.get("required",True): fail(label+" is required")
            values[key]="" if val in ("",None) else val
            continue
        try:
            if kind in ("integer","ref"):
                if isinstance(val,bool) or isinstance(val,float) and not val.is_integer(): raise ValueError()
                val=int(val)
            elif kind=="number":
                import math
                val=float(val)
                if not math.isfinite(val): raise ValueError()
                val=round(val,2)
            elif kind=="date": val=dt.date.fromisoformat(str(val)).isoformat()
            elif kind=="datetime-local":
                parsed=dt.datetime.fromisoformat(str(val))
                if parsed.tzinfo is not None: raise ValueError()
                val=parsed.replace(second=0,microsecond=0).isoformat(timespec="minutes")
            else: val=str(val).strip()
        except (TypeError,ValueError,OverflowError): fail(label+" has an invalid value")
        if isinstance(val,str) and len(val)>f.get("max_length",20000 if kind=="textarea" else 240): fail(label+" is too long")
        if isinstance(val,str) and not val and f.get("required",True): fail(label+" is required")
        if kind=="email":
            import re
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",val): fail(label+" must be a valid email")
        if kind=="select" and val not in f["options"]: fail(label+" has an invalid option")
        if kind in ("integer","number"):
            if val<f.get("min",0) or val>f.get("max",100000000): fail(label+" is out of range")
        if kind=="ref": store.get(f["entity"],val)
        values[key]=val
    return values

def create_app(spec, db_path=None):
    cfg=spec.CONFIG
    db=Database(db_path or os.environ.get("DEMO_DB",str(ROOT/"data"/"demo.sqlite3")),spec.seed)
    app=FastAPI(title=cfg["name"],description=cfg["description"],version="1.0.0")
    app.state.db=db
    @app.get("/health")
    def health():
        with db.session() as s: s.conn.execute("SELECT 1")
        return {"status":"ok","project":cfg["name"]}
    @app.get("/api/schema")
    def schema(): return cfg
    @app.get("/api/state")
    def state():
        with db.session() as s:
            return {name:s.all(name) for name in cfg["entities"]}
    def model(name):
        if name not in cfg["entities"]: fail("Unknown collection",404)
        return cfg["entities"][name]
    @app.post("/api/records/{name}", status_code=201)
    def create(name:str,data:dict=Body(...)):
        e=model(name)
        if not e["creatable"]: fail("Create this item using its workflow",405)
        with db.session(write=True) as s:
            row=validate(e["fields"],data,s)
            row=spec.before_save(s,name,row,None) if hasattr(spec,"before_save") else row
            created=s.create(name,row)
            if hasattr(spec,"after_save"): spec.after_save(s,name,created,None)
            return created
    @app.patch("/api/records/{name}/{key}")
    def update(name:str,key:int,data:dict=Body(...)):
        e=model(name)
        if not e["editable"]: fail("This item is managed by its workflow",405)
        with db.session(write=True) as s:
            old=s.get(name,key)
            row=validate(e["fields"],{**{f["key"]:old.get(f["key"]) for f in e["fields"]},**data},s)
            row=spec.before_save(s,name,row,old) if hasattr(spec,"before_save") else row
            updated=s.update(name,key,row)
            if hasattr(spec,"after_save"): spec.after_save(s,name,updated,old)
            return updated
    @app.delete("/api/records/{name}/{key}")
    def delete(name:str,key:int):
        e=model(name)
        if not e["deletable"]: fail("Deletion not available for this collection",405)
        with db.session(write=True) as s:
            for n,ent in cfg["entities"].items():
                for f in ent["fields"]:
                    if f["kind"]=="ref" and f["entity"]==name and any(r.get(f["key"])==key for r in s.all(n)):
                        fail("Record is in use and cannot be removed",409)
            s.delete(name,key)
        return {"message":"Deleted"}
    @app.post("/api/actions/{key}")
    def perform(key:str,data:dict=Body(...)):
        a=next((a for a in cfg.get("actions",[]) if a["key"]==key),None)
        if not a: fail("Unknown action",404)
        with db.session(write=True) as s:
            return spec.perform(s,key,validate(a["fields"],data,s))
    if hasattr(spec,"install_routes"): spec.install_routes(app,db)
    app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
    @app.get("/",include_in_schema=False)
    def index(): return FileResponse(ROOT/"static"/"index.html")
    return app
