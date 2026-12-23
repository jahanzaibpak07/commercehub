import unittest
from tests.helpers import WorkflowBase
class TestWorkflow(WorkflowBase, unittest.TestCase):
    def test_stock_reserved_and_restored(self):
        p=self.state("products")[0]
        self.action("place",{"customer":"A","product":p["id"],"quantity":p["stock"]+1},409)
        order=self.action("place",{"customer":"A","product":p["id"],"quantity":2})
        self.assertEqual(order["total"],round(p["price"]*2,2))
        self.assertEqual(next(x for x in self.state("products") if x["id"]==p["id"])["stock"],p["stock"]-2)
        self.action("status",{"order":order["id"],"status":"Cancelled"})
        self.action("status",{"order":order["id"],"status":"Cancelled"},409)
        self.assertEqual(next(x for x in self.state("products") if x["id"]==p["id"])["stock"],p["stock"])
        self.assertIn("output",self.action("low_stock",{}))
