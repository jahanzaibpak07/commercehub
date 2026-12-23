from tests.test_common import TestSupport
class WorkflowBase(TestSupport):
    def state(self,name):return self.client.get("/api/state").json()[name]
    def action(self,name,data,code=200):
        res=self.client.post("/api/actions/"+name,json=data)
        self.assertEqual(res.status_code,code,res.text)
        return res.json()
    def create(self,name,data,code=201):
        res=self.client.post("/api/records/"+name,json=data)
        self.assertEqual(res.status_code,code,res.text)
        return res.json()
    def update(self,name,key,data,code=200):
        res=self.client.patch(f"/api/records/{name}/{key}",json=data)
        self.assertEqual(res.status_code,code,res.text)
        return res.json()
