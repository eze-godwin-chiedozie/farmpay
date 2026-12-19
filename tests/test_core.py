import unittest

from farmpay.core import Cooperative, OrderStatus, to_stroops, to_xlm
from farmpay.demo import run_offline


class TestMoney(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(to_xlm(to_stroops("25.5")), "25.5")

    def test_rejects_bad(self):
        for bad in ["0", "-1", "abc"]:
            with self.assertRaises(ValueError):
                to_stroops(bad)


class TestEscrowFlow(unittest.TestCase):
    def setUp(self):
        self.coop = Cooperative("Test Coop")
        self.a = self.coop.add_member("A")
        self.b = self.coop.add_member("B")
        self.order = self.coop.create_order("Feed", "Supplier", "100")

    def test_full_milestone_release(self):
        self.coop.contribute(self.order.id, self.a.id, "60")
        self.assertEqual(self.order.status, OrderStatus.OPEN)
        self.coop.contribute(self.order.id, self.b.id, "40")
        self.assertEqual(self.order.status, OrderStatus.FUNDED)
        with self.assertRaises(ValueError):
            self.coop.confirm_and_release(self.order.id)  # not delivered yet
        self.coop.mark_delivered(self.order.id)
        self.coop.confirm_and_release(self.order.id, tx_hash="abc")
        self.assertEqual(self.order.status, OrderStatus.RELEASED)

    def test_no_contribute_after_funded(self):
        self.coop.contribute(self.order.id, self.a.id, "100")
        with self.assertRaises(ValueError):
            self.coop.contribute(self.order.id, self.b.id, "1")

    def test_refund(self):
        self.coop.contribute(self.order.id, self.a.id, "10")
        self.coop.refund(self.order.id)
        self.assertEqual(self.order.status, OrderStatus.REFUNDED)

    def test_goal(self):
        g = self.coop.add_goal(self.a.id, "Chicks", "200")
        self.coop.save_to_goal(g.id, "50")
        self.assertEqual(g.progress_pct, 25.0)

    def test_demo(self):
        s = run_offline()
        self.assertEqual(s["orders"][0]["status"], "released")
        self.assertEqual(s["orders"][0]["raised_xlm"], "300")


if __name__ == "__main__":
    unittest.main()
