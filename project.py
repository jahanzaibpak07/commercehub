from engine import field as f, entity as e, action as a, metric as m, fail
from datetime import datetime
P=[f("name","Product"), f("sku","SKU"), f("price","Unit price","number",format="currency"),f("stock","Available","integer"),f("threshold","Low-stock level","integer",default=5)]
O=[f("customer","Customer"),f("product","Product","ref",entity="products",display="name"),f("quantity","Quantity","integer",min=1),f("total","Total","number",format="currency"),f("status","Status","select",options=["Processing","Paid","Delivered","Cancelled"]), f("created","Created","datetime-local")]
CONFIG=dict(name="CommerceHub",mark="CH",accent="#d75b12",nav="#222d3b",description="Manage stock, create orders and monitor fulfillment.",entities={"products":e("Product inventory","Product",P,deletable=True),"orders":e("Orders","Order",O,editable=False,creatable=False)},metrics=[m("Products","products"),m("Units in stock","products",total="stock"),m("Orders processing","orders",field="status",matches="Processing"),m("Paid revenue","orders",field="status",matches=["Paid","Delivered"],total="total",format="currency")],actions=[a("place","Create order",[f("customer","Customer"),f("product","Product","ref",entity="products",display="name"),f("quantity","Quantity","integer",min=1)]),a("status","Update fulfillment",[f("order","Order","ref",entity="orders",display="customer"),f("status","Status","select",options=["Paid","Delivered","Cancelled"])]),a("low_stock","Low-stock report")])
def seed(s):
    for name,sku,p,q in [("Wireless headphones","WH-01",79.99,42),("Travel backpack","TB-02",49.95,4),("Smart watch","SW-03",129.00,18),("Desk lamp","DL-04",32.00,3),("Water bottle","WB-05",19.99,25)]:s.create("products",dict(name=name,sku=sku,price=p,stock=q,threshold=5))
def before_save(s,name,row,old):
    if name=="products" and any(x["sku"].lower()==row["sku"].lower() and x["id"]!=(old or {}).get("id") for x in s.all(name)):fail("SKU must be unique",409)
    return row
def perform(s,key,d):
    if key=="place":
        p=s.get("products",d["product"])
        if p["stock"]<d["quantity"]:fail("Insufficient inventory",409)
        s.update("products",p["id"],{"stock":p["stock"]-d["quantity"]})
        return s.create("orders",{**d,"total":round(p["price"]*d["quantity"],2),"status":"Processing","created":datetime.now().isoformat(timespec="minutes")})
    if key=="status":
        order=s.get("orders",d["order"]);status=d["status"];allowed={"Processing":["Paid","Cancelled"],"Paid":["Delivered","Cancelled"],"Delivered":[],"Cancelled":[]}
        if status not in allowed[order["status"]]:fail("Invalid fulfillment transition",409)
        if status=="Cancelled":
            p=s.get("products",order["product"]);s.update("products",p["id"],{"stock":p["stock"]+order["quantity"]})
        return s.update("orders",order["id"],{"status":status})
    low=[f'{p["name"]}: {p["stock"]} units (threshold {p["threshold"]})' for p in s.all("products") if p["stock"]<=p["threshold"]]
    return {"output":"\n".join(low) or "All inventory levels are healthy."}
