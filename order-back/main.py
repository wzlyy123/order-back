from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3
from typing import List, Dict, Any

app = FastAPI()

def init_db():
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS dish
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT,
                  price REAL,
                  category TEXT,
                  status INTEGER DEFAULT 1)''')
    c.execute('''CREATE TABLE IF NOT EXISTS orders
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  table_no TEXT,
                  total REAL,
                  status TEXT DEFAULT 'pending',
                  create_time TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS order_item
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  order_id INTEGER,
                  dish_id INTEGER,
                  dish_name TEXT,
                  price REAL,
                  count INTEGER)''')
    c.execute("SELECT COUNT(*) FROM dish")
    if c.fetchone()[0] == 0:
        sample = [
            ("红烧肉", 32, "热菜"),
            ("凉拌黄瓜", 12, "凉菜"),
            ("番茄炒蛋", 18, "热菜"),
            ("米饭", 2, "主食")
        ]
        for row in sample:
            c.execute("INSERT INTO dish(name,price,category) VALUES (?,?,?)", row)
    conn.commit()
    conn.close()

init_db()

class CartItem(BaseModel):
    dish_id: int
    dish_name: str
    price: float
    count: int

class OrderSubmit(BaseModel):
    table_no: str
    items: List[CartItem]
    total: float

class StatusBody(BaseModel):
    status: int | str

class DishForm(BaseModel):
    name: str
    price: float
    category: str

@app.get("/dish")
def get_dish() -> List[Dict[str, Any]]:
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute("SELECT id,name,price,category FROM dish WHERE status=1")
    rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "price": r[2], "category": r[3]} for r in rows]

@app.get("/dish/all")
def get_all_dish():
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute("SELECT id,name,price,category,status FROM dish")
    rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "price": r[2], "category": r[3], "status": r[4]} for r in rows]

@app.post("/dish")
def add_dish(d: DishForm):
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute("INSERT INTO dish(name,price,category) VALUES (?,?,?)", (d.name, d.price, d.category))
    conn.commit()
    conn.close()
    return {"ok": True}

@app.put("/dish/{did}/status")
def dish_status(did: int, b: StatusBody):
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute("UPDATE dish SET status=? WHERE id=?", (int(b.status), did))
    conn.commit()
    conn.close()
    return {"ok": True}

@app.delete("/dish/{did}")
def del_dish(did: int):
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute("DELETE FROM dish WHERE id=?", (did,))
    conn.commit()
    conn.close()
    return {"ok": True}

@app.post("/order")
def create_order(od: OrderSubmit):
    import datetime
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute(
        "INSERT INTO orders(table_no,total,status,create_time) VALUES (?,?,?,?)",
        (od.table_no, od.total, "pending", now)
    )
    order_id = c.lastrowid
    for it in od.items:
        c.execute(
            "INSERT INTO order_item(order_id,dish_id,dish_name,price,count) VALUES (?,?,?,?,?)",
            (order_id, it.dish_id, it.price, it.count)
        )
    conn.commit()
    conn.close()
    return {"code": 200, "msg": "下单成功", "order_id": order_id}

@app.get("/order")
def list_order():
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute("SELECT id,table_no,total,status,create_time FROM orders ORDER BY id DESC")
    orders = c.fetchall()
    res = []
    for o in orders:
        c.execute("SELECT dish_name,price,count FROM order_item WHERE order_id=?", (o[0],))
        items = c.fetchall()
        res.append({
            "id": o[0],
            "table_no": o[1],
            "total": o[2],
            "status": o[3],
            "create_time": o[4],
            "items": [{"name": i[0], "price": i[1], "count": i[2]} for i in items]
        })
    conn.close()
    return res

@app.put("/order/{oid}/status")
def update_status(oid: int, body: StatusBody):
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute("UPDATE orders SET status=? WHERE id=?", (body.status, oid))
    conn.commit()
    conn.close()
    return {"ok": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0")
